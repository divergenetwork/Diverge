// What a client's request frame carries for a message.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { Identity } from "../../../../../../shared/identity.js";
import { Reader, Writer } from "../../../../postcard.js";
import { identityLength, readIdentity, writeIdentity } from "../../../postcard.js";

/**
 * Send one message to one identity. The tag, the receiver's identity
 * as postcard — its `issuer`, then its `subject`, each a varint byte
 * length and that many bytes of UTF-8 — and then the body, running to
 * the end of the payload, with no length before it, since the payload
 * already ends where the body does.
 */
export const Frame = z.object({
  /** The receiver: the identity whose listen scope the message is for. */
  to: Identity,
  /** The body. The provider neither reads nor changes it. */
  body: z.custom<Uint8Array>((value) => value instanceof Uint8Array),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 28;

/** The tag, the receiver as postcard, and the body as it is. */
export function encode(frame: Frame): Uint8Array {
  const writer = new Writer().u8(TAG);
  writeIdentity(writer, frame.to);
  return writer.raw(frame.body).finish();
}

/** The request out of its payload: the tag, the receiver, and the rest the body. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  const to = readIdentity(new Reader(rest));
  return { to, body: rest.slice(identityLength(to)) };
}
