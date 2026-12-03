// The connector's half.

import type { Connection } from "../connection.js";
import { decodeAnswer, encodeOffer, encodeProof, type Answer } from "../frame/auth.js";
import type { Authenticator, Judged, Presented } from "./authenticator.js";
import { HandshakeError } from "./error.js";
import { Exchange } from "./exchange.js";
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
 *    and a one-time key pair made for this connection. The pair's
 *    public half, the identity key and the token are sent as the
 *    connection's first frame.
 * 2. The connectee's frame is read: its one-time key, its identity
 *    key, its signature, its token.
 * 3. That token is verified by `authenticator`, `address` being the
 *    connectee's. Its issuer need not be this end's.
 * 4. The connectee's identity key is the one its token names: its
 *    thumbprint is the token's.
 * 5. The connectee's signature is checked against that key, over the
 *    transcript.
 * 6. The shared secret is agreed. A one-time key that is no point of
 *    the curve ends the handshake.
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
  let exchange: Exchange;
  try {
    exchange = await Exchange.new();
  } catch (cause) {
    throw new HandshakeError("exchange", cause);
  }
  const ours = exchange.public;
  send(connection, encodeOffer({ exchange: ours, key: presented.key, token: presented.token }));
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
  const said = transcript(ours, answer.exchange, presented.token, answer.token);
  // Steps 4 to 8: any failure lets go of what step 3 took.
  try {
    if (!same(await thumbprint(answer.key), judged.thumbprint)) {
      throw new HandshakeError("key");
    }
    if (!(await proven(said, "connectee", answer.key, answer.signature))) {
      throw new HandshakeError("signature");
    }
    const shared = await exchange.agree(answer.exchange);
    if (shared === undefined) {
      throw new HandshakeError("exchange");
    }
    const { connector, connectee } = await seals(said, shared);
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
