// A delete's answer.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { Agent } from "../../../../../../civilization/key/agent.js";
import { Error } from "../../../../../../shared/error.js";

/** What follows the `InUse` tag, as JSON. */
const InUse = z.object({
  /** The agents that have it, in the order they came to: at least one. */
  agents: z.array(Agent),
});

/**
 * A delete's answer: the tool is deleted, no tool is the one named, agents
 * have it, forbidden, or a failure. Exactly one per scope, before the
 * finish.
 */
export const Frame = z.union([
  /** The tool is deleted. Tag `0`. */
  z.literal("deleted"),
  /** No tool is the one named; nothing changed. Tag `1`. */
  z.literal("not_found"),
  /** The agents named here have the tool, by their declaring it or their records listing it; nothing changed. Tag `2`, then `{"agents":[…]}`. */
  z.strictObject({ in_use: InUse }),
  /** The account the request is served for holds no grant allowing it; nothing changed. Tag `3`. */
  z.literal("forbidden"),
  /** A failure. The tool is as it was. See `shared.error.Error` for why it says so little. Tag `4`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const DELETED = 0;
const NOT_FOUND = 1;
const IN_USE = 2;
const FORBIDDEN = 3;
const ERROR = 4;

/**
 * A frame out of its payload: the tag byte, then the variant's own
 * JSON, parsed as what the tag promised — nothing for a bare
 * answer, the error's value for a failure, the agents that have the
 * tool for `in_use`. A tag that names no variant is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DELETED:
      return "deleted";
    case NOT_FOUND:
      return "not_found";
    case IN_USE:
      return { in_use: InUse.parse(jsonOf(rest)) };
    case FORBIDDEN:
      return "forbidden";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
