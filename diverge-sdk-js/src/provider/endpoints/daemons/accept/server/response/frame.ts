// What a server's response frame carries for an accept.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import { Accepting } from "./accepting.js";

/**
 * An accept's answer: the daemon's identity, and then nothing for as
 * long as the scope lives — or a refusal, or a failure. A payload
 * leads with one byte saying which, and the rest is that variant's
 * own JSON, or nothing for `already_open` and `unsupported`.
 *
 * | the scope | means |
 * |-----------|-------|
 * | an identity, then nothing, and stays open | the daemon accepts; every connection arrives as a channel |
 * | already open, then a finish | it does not: this connection, or another under the identity, accepts here already |
 * | unsupported, then a finish | it does not: the provider relays no daemon connections |
 * | an error, then a finish | it does not: the provider could not serve it |
 * | a finish, with no error | the accept is over — the cancel, or the connection |
 */
export const Frame = z.union([
  /** The daemon accepts, under this identity. Tag `0`. */
  z.strictObject({ accepting: Accepting }),
  /** A failure; it ends the scope. Tag `1`. */
  z.strictObject({ error: Error }),
  /** Refused: this connection has an accept open already, or another connection under the same identity has. Tag `2`. */
  z.literal("already_open"),
  /** Refused: the provider does not state the `connections` capability. Tag `3`. */
  z.literal("unsupported"),
]);
export type Frame = z.infer<typeof Frame>;

const ACCEPTING = 0;
const ERROR = 1;
const ALREADY_OPEN = 2;
const UNSUPPORTED = 3;

/** The tag, then the variant's JSON, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "already_open") {
    return tagged(ALREADY_OPEN);
  }
  if (frame === "unsupported") {
    return tagged(UNSUPPORTED);
  }
  if ("accepting" in frame) {
    const { issuer, subject } = frame.accepting.identity;
    return tagged(ACCEPTING, json({ identity: { issuer, subject } }));
  }
  return tagged(ERROR, json(frame.error));
}

/** A frame out of its payload. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ACCEPTING:
      return { accepting: Accepting.parse(jsonOf(rest)) };
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case ALREADY_OPEN:
      return "already_open";
    case UNSUPPORTED:
      return "unsupported";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
