// What a client's request frame carries for an announce.

import { z } from "zod";
import { DecodeError, splitTag, text } from "../../../../../../wire/decode.js";
import { utf8 } from "../../../../../../wire/encode.js";
import { Description, check } from "../../../../../../shared/description.js";

/**
 * Ask a provider to list the caller's identity in its
 * `daemons.list`, with this announcement where it carries one, for
 * as long as the scope is open. The identity announced is the one the
 * connection was authorized under, and nothing else names it.
 *
 * The layout:
 *
 * 1. **The tag.** The first byte, `29`.
 * 2. **The announcement.** Every byte after the tag: the
 *    `Description` as UTF-8, and nothing else — no length. No byte
 *    after the tag is an announce with no text.
 * 3. **Malformed.** Bytes that are not UTF-8, and text that breaks a
 *    rule of `Description`.
 */
export const Frame = z.object({
  /** The text the caller is listed with, if it gives one. */
  announcement: Description.nullable(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests; see the table in `provider.endpoints`. */
const TAG = 29;

/** The tag, then the announcement's own bytes. */
export function encode(frame: Frame): Uint8Array {
  if (frame.announcement === null) {
    return Uint8Array.of(TAG);
  }
  const body = utf8(frame.announcement);
  const out = new Uint8Array(1 + body.length);
  out[0] = TAG;
  out.set(body, 1);
  return out;
}

/** The request out of its payload: text that is not UTF-8, or breaks a rule of `Description`, is the `body` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  if (rest.length === 0) {
    return { announcement: null };
  }
  const announcement = text(rest);
  const broken = check(announcement);
  if (broken !== undefined) {
    throw new DecodeError("body", undefined, broken);
  }
  return { announcement };
}
