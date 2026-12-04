// The connector's half.

import type { Connection } from "../connection.js";
import { decodeAnswer, encodeOffer, encodeProof, type Answer } from "../frame/auth.js";
import type { Authenticator, Judged, Presented } from "./authenticator.js";
import { HandshakeError } from "./error.js";
import { Offered } from "./exchange.js";
import { receive, send } from "./frame.js";
import type { Handshook } from "./handshook.js";
import { thumbprint } from "./thumbprint.js";
import { proven, seals, signed, transcript } from "./transcript.js";
import { same } from "./same.js";

/**
 * The handshake, from the end that dialled — see the rules in
 * `index.ts`:
 *
 * 1. This end's token, its key and its signer, from `authenticator`,
 *    and two one-time key pairs made for this connection, an X25519
 *    pair and an ML-KEM-1024 pair. Their public halves, the identity
 *    key and the token are sent as the connection's first frame.
 * 2. The connectee's frame is read: its one-time X25519 key, its
 *    ciphertext, its identity key, its signature, its token.
 * 3. That token is verified by `authenticator`, `address` being the
 *    connectee's. Its issuer need not be this end's.
 * 4. The connectee's identity key is the one its token names: its
 *    thumbprint is the token's.
 * 5. The connectee's signature is checked against that key, over the
 *    transcript.
 * 6. The shared secret is agreed: the ciphertext decapsulated, and the
 *    X25519 secret computed. An X25519 secret that is all zero ends
 *    the handshake.
 * 7. This end's signature over the transcript is sent as its last
 *    handshake frame.
 * 8. The connection is sealed, in the same turn as the proof is sent:
 *    what this end sends under the connector's key, what it receives
 *    under the connectee's. Nothing sent after the proof is read in
 *    the clear.
 *
 * A failure after step 3 accepted the connectee is reported to
 * `authenticator` as `abandon`ed. Every failure is the
 * `HandshakeError`, with nothing sent after it; the caller closes the
 * connection, and the close is the whole answer.
 */
export async function connect(connection: Connection, authenticator: Authenticator, address: string): Promise<Handshook> {
  // Step 1.
  let presented: Presented;
  try {
    presented = await authenticator.present();
  } catch (cause) {
    throw new HandshakeError("present", cause);
  }
  const offered = Offered.new();
  const ours = offered.exchange;
  const encapsulation = offered.encapsulation;
  send(connection, encodeOffer({ exchange: ours, encapsulation, key: presented.key, token: presented.token }));
  // Step 2.
  const payload = await receive(connection);
  let answer: Answer;
  try {
    answer = decodeAnswer(payload);
  } catch (cause) {
    throw new HandshakeError("malformed", cause);
  }
  // Step 3.
  let judged: Judged;
  try {
    judged = await authenticator.verify(answer.token, address);
  } catch (cause) {
    throw new HandshakeError("refused", cause);
  }
  const said = transcript(ours, encapsulation, answer.exchange, answer.ciphertext, presented.token, answer.token);
  // Steps 4 to 8: any failure lets go of what step 3 took.
  try {
    if (!same(await thumbprint(answer.key), judged.thumbprint)) {
      throw new HandshakeError("key");
    }
    if (!proven(said, "connectee", answer.key, answer.signature)) {
      throw new HandshakeError("signature");
    }
    const shared = offered.agree(answer.exchange, answer.ciphertext);
    if (shared === undefined) {
      throw new HandshakeError("exchange");
    }
    const { connector, connectee } = await seals(said, shared);
    shared.fill(0);
    let signature: Uint8Array;
    try {
      signature = await presented.sign(signed(said, "connector"));
    } catch (cause) {
      throw new HandshakeError("present", cause);
    }
    // Steps 7 and 8, with nothing awaited between.
    send(connection, encodeProof({ signature }));
    connection.seal(connector, connectee);
    return { connection, peer: judged.peer };
  } catch (error) {
    await authenticator.abandon?.(judged.peer);
    throw error instanceof HandshakeError ? error : new HandshakeError("send", error);
  }
}
