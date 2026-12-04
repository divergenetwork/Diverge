// The connectee's half.

import type { Connection } from "../connection.js";
import { decodeOffer, decodeProof, encodeAnswer, type Offer, type Proof } from "../frame/auth.js";
import type { Authenticator, Judged, Presented } from "./authenticator.js";
import { HandshakeError } from "./error.js";
import { answer } from "./exchange.js";
import { receive, send } from "./frame.js";
import type { Handshook } from "./handshook.js";
import { same } from "./same.js";
import { thumbprint } from "./thumbprint.js";
import { proven, seals, signed, transcript } from "./transcript.js";

/**
 * The handshake, from the end that accepted — see the rules in
 * `index.ts`:
 *
 * 1. The connector's first frame is read: its one-time X25519 key, its
 *    encapsulation key, its identity key and its token.
 * 2. That token is verified by `authenticator`, `address` being the
 *    connector's.
 * 3. The connector's identity key is the one its token names: its
 *    thumbprint is the token's.
 * 4. This end's token, its key and its signer, from `authenticator` —
 *    the one identity it answers as, whatever the connector's issuer.
 * 5. The shared secret is agreed: a one-time X25519 key pair made for
 *    this connection, its secret computed with the connector's X25519
 *    key, and a shared secret encapsulated to the connector's
 *    encapsulation key. An encapsulation key that is not one, and an
 *    X25519 secret that is all zero, end the handshake.
 * 6. The one-time X25519 public key, the ciphertext, the identity key,
 *    this end's signature over the transcript, and the token are sent
 *    as this end's one handshake frame.
 * 7. The connector's last handshake frame is read: its signature,
 *    checked against the connector's identity key, over the
 *    transcript.
 * 8. The connection is sealed: what this end sends under the
 *    connectee's key, what it receives under the connector's. The
 *    keys are drawn before the answer is sent, and the sealing takes
 *    hold from the message after the proof, since a transport may hand
 *    over the proof and the sealed frames behind it at once; nothing
 *    is sent until the proof is checked.
 *
 * A failure after step 2 accepted the connector is reported to
 * `authenticator` as `abandon`ed. Every failure is the
 * `HandshakeError`, with nothing sent after it: a connector this end
 * does not accept earns no frame, and neither does any connector of an
 * end that has no identity to answer as. The caller closes the
 * connection, and the close is the whole answer.
 */
export async function accept(connection: Connection, authenticator: Authenticator, address: string): Promise<Handshook> {
  // Step 1.
  const payload = await receive(connection);
  let offer: Offer;
  try {
    offer = decodeOffer(payload);
  } catch (cause) {
    throw new HandshakeError("malformed", cause);
  }
  // Step 2.
  let judged: Judged;
  try {
    judged = await authenticator.verify(offer.token, address);
  } catch (cause) {
    throw new HandshakeError("refused", cause);
  }
  // Steps 3 to 8: any failure lets go of what step 2 took.
  try {
    if (!same(await thumbprint(offer.key), judged.thumbprint)) {
      throw new HandshakeError("key");
    }
    let presented: Presented;
    try {
      presented = await authenticator.present();
    } catch (cause) {
      throw new HandshakeError("present", cause);
    }
    // Step 5.
    const answered = answer(offer.exchange, offer.encapsulation);
    if (answered === undefined) {
      throw new HandshakeError("exchange");
    }
    const said = transcript(offer.exchange, offer.encapsulation, answered.exchange, answered.ciphertext, offer.token, presented.token);
    let signature: Uint8Array;
    try {
      signature = await presented.sign(signed(said, "connectee"));
    } catch (cause) {
      throw new HandshakeError("present", cause);
    }
    // Step 8, drawn before the answer is sent: the proof that answers
    // it is the last frame in the clear, and the connection is sealed
    // from the message after it on, however soon that message follows.
    const { connector, connectee } = await seals(said, answered.shared);
    answered.shared.fill(0);
    connection.sealAfterNext(connectee, connector);
    // Step 6.
    send(connection, encodeAnswer({ exchange: answered.exchange, ciphertext: answered.ciphertext, key: presented.key, signature, token: presented.token }));
    // Step 7.
    const last = await receive(connection);
    let proof: Proof;
    try {
      proof = decodeProof(last);
    } catch (cause) {
      throw new HandshakeError("malformed", cause);
    }
    if (!proven(said, "connector", offer.key, proof.signature)) {
      throw new HandshakeError("signature");
    }
    return { connection, peer: judged.peer };
  } catch (error) {
    await authenticator.abandon?.(judged.peer);
    throw error instanceof HandshakeError ? error : new HandshakeError("send", error);
  }
}
