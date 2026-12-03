// The handshake's frames, written and read.

import type { Connection } from "../connection.js";
import { encodeClientFrame } from "../frame/client.js";
import { decodeClientFrame } from "../frame/client.js";
import { HandshakeError } from "./error.js";

/**
 * Send `payload` as a type `0` frame. The frame's layout is the same
 * in both directions, so the client half's encoding serves either end.
 * A connection already over is the `send` error.
 */
export function send(connection: Connection, payload: Uint8Array): void {
  try {
    connection.send(encodeClientFrame({ kind: "auth", payload }));
  } catch (cause) {
    throw new HandshakeError("send", cause);
  }
}

/**
 * The other end's next frame, which must be a type `0` frame: its
 * payload, for the caller to read as the one the handshake expects
 * there. The connection ending first is `ended`; any other frame — one
 * that will not decode, or one of another type — is `not_auth`.
 */
export async function receive(connection: Connection): Promise<Uint8Array> {
  const bytes = await connection.frames.next();
  if (bytes === undefined) {
    throw new HandshakeError("ended");
  }
  let decoded;
  try {
    decoded = decodeClientFrame(bytes);
  } catch (cause) {
    throw new HandshakeError("not_auth", cause);
  }
  if (decoded.kind !== "auth") {
    throw new HandshakeError("not_auth");
  }
  return decoded.payload;
}
