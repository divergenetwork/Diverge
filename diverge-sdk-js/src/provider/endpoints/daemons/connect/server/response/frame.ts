// What a server's response frame carries for a connect.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * A connect's answer: the connection open, and then every server
 * frame the acceptor sends on it, one per response, for as long as
 * the scope lives — or a failure. A payload leads with one byte
 * saying which, and the rest is that variant's own bytes: nothing,
 * the error's JSON, or one server frame as the acceptor sent it,
 * forwarded whole.
 *
 * | the scope | means |
 * |-----------|-------|
 * | connected, then frames as they come, and stays open | the connection is open |
 * | an error, then a finish | it never was: no daemon accepts under the identity, or it declined |
 * | unsupported, then a finish | it never was: the provider relays no daemon connections |
 * | a finish, with no error | the acceptor hung up, or stopped accepting |
 */
export const Frame = z.union([
  /** The acceptor took the connection. Tag `0`, once, first. */
  z.literal("connected"),
  /** A failure, which ends the scope: `{"kind":"missing"}` for an identity no daemon accepts under here, `{"kind":"denied"}` for an acceptor that declined. Tag `1`. */
  z.strictObject({ error: Error }),
  /** One server frame of the acceptor's, after the connected, as its bytes. Tag `2`. */
  z.strictObject({ frame: z.custom<Uint8Array>((value) => value instanceof Uint8Array) }),
  /** Refused: the provider does not state the `connections` capability. Tag `3`. */
  z.literal("unsupported"),
]);
export type Frame = z.infer<typeof Frame>;

const CONNECTED = 0;
const ERROR = 1;
const FRAME = 2;
const UNSUPPORTED = 3;

/** The tag, then nothing, the error's JSON, or the frame's bytes as they are. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "connected") {
    return tagged(CONNECTED);
  }
  if (frame === "unsupported") {
    return tagged(UNSUPPORTED);
  }
  if ("frame" in frame) {
    return tagged(FRAME, frame.frame);
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case CONNECTED:
      return "connected";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case FRAME:
      return { frame: rest };
    case UNSUPPORTED:
      return "unsupported";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
