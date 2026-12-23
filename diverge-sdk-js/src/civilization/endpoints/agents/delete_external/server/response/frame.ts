// A delete_external's answer.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { Error } from "../../../../../../shared/error.js";

/**
 * A delete_external's answer: deleted, none such, forbidden, a
 * failure, or listed. Exactly one per scope, before the finish.
 */
export const Frame = z.union([
  /** The record is deleted, and the other civilization asked once to delete the agent there. Tag `0`. */
  z.literal("deleted"),
  /** No record of the agent is of that civilization and route; nothing changed. Tag `1`. */
  z.literal("not_found"),
  /** The account the request is served for holds no grant allowing it; nothing changed. Tag `2`. */
  z.literal("forbidden"),
  /** A failure; nothing changed. See `shared.error.Error` for why it says so little. Tag `3`. */
  z.strictObject({ error: Error }),
  /** The agent still lists a tool of that civilization and route; nothing changed. Take the tools off first. Tag `4`. */
  z.literal("listed"),
]);
export type Frame = z.infer<typeof Frame>;

const DELETED = 0;
const NOT_FOUND = 1;
const FORBIDDEN = 2;
const ERROR = 3;
const LISTED = 4;

/**
 * A frame out of its payload: the tag byte, then the variant's own
 * JSON, parsed as what the tag promised — nothing for a bare
 * answer, the error's value for a failure. A tag that names no
 * variant is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DELETED:
      return "deleted";
    case NOT_FOUND:
      return "not_found";
    case FORBIDDEN:
      return "forbidden";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case LISTED:
      return "listed";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
