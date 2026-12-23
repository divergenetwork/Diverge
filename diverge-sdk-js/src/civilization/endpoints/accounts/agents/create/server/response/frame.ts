// A create's answer.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../wire/decode.js";
import { Error } from "../../../../../../../shared/error.js";
import { Lease } from "../../../../../../../civilization/endpoints/accounts/agents/lease.js";

/**
 * A create's answer: the agent is held, newly or already, no account is
 * the one named, forbidden, or a failure. Exactly one per scope, before
 * the finish.
 */
export const Frame = z.union([
  /** The agent is held, newly; the lease is when it ends. Tag `0`. */
  z.strictObject({ created: Lease }),
  /** No account is the one named; nothing changed. Tag `1`. */
  z.literal("not_found"),
  /**
   * The account the request is served for holds no grant allowing it;
   * nothing changed. Tag `2`.
   */
  z.literal("forbidden"),
  /**
   * A failure; nothing changed. See `shared.error.Error` for why it says
   * so little. Tag `3`.
   */
  z.strictObject({ error: Error }),
  /**
   * The account held the agent already; its lease is renewed, and is
   * when it now ends. Tag `4`.
   */
  z.strictObject({ exists: Lease }),
]);
export type Frame = z.infer<typeof Frame>;

const CREATED = 0;
const NOT_FOUND = 1;
const FORBIDDEN = 2;
const ERROR = 3;
const EXISTS = 4;

/**
 * A frame out of its payload: the tag byte, then the variant's own
 * JSON, parsed as what the tag promised — nothing for a bare
 * answer, the variant's value otherwise. A tag that names no variant
 * is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case CREATED:
      return { created: Lease.parse(jsonOf(rest)) };
    case NOT_FOUND:
      return "not_found";
    case FORBIDDEN:
      return "forbidden";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case EXISTS:
      return { exists: Lease.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
