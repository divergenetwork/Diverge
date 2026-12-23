// An attach's answer.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../wire/decode.js";
import { Error } from "../../../../../../../shared/error.js";

/**
 * An attach's answer: the tool attached, none such, forbidden, a
 * failure, or no such tool. Exactly one per scope, before the finish.
 */
export const Frame = z.union([
  /** The tool is attached to the agent. Tag `0`. */
  z.literal("attached"),
  /**
   * The account holds no such agent, or no account is the one named;
   * nothing changed. Tag `1`.
   */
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
   * No tool template is the one named, or its tool is one agent's own
   * and is served to no connect; nothing changed. Tag `4`.
   */
  z.literal("no_tool"),
]);
export type Frame = z.infer<typeof Frame>;

const ATTACHED = 0;
const NOT_FOUND = 1;
const FORBIDDEN = 2;
const ERROR = 3;
const NO_TOOL = 4;

/**
 * A frame out of its payload: the tag byte, then the variant's own
 * JSON, parsed as what the tag promised — nothing for a bare
 * answer, the variant's value otherwise. A tag that names no variant
 * is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ATTACHED:
      return "attached";
    case NOT_FOUND:
      return "not_found";
    case FORBIDDEN:
      return "forbidden";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case NO_TOOL:
      return "no_tool";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
