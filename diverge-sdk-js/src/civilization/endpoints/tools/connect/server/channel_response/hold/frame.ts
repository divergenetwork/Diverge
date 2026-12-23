// What a server's channel response frame carries for a hold.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../wire/decode.js";
import { Error } from "../../../../../../../shared/error.js";

/**
 * The answer to a `hold` — see `client.channel_request.Frame`:
 * exactly one frame, then nothing until the channel's finish.
 *
 * A payload leads with one byte saying which — `0` for `held`, which
 * carries nothing; `1` for `error`, which carries its JSON after it.
 * The rules:
 *
 * 1. **`held` is the tool running, and held.** The civilization sends it
 *    once the tool's container is up, started for the hold where it
 *    was down. From it to the channel's finish the tool is held as a
 *    tool is by an agent of its own civilization's that holds its tools:
 *    nothing stops it for want of use.
 * 2. **`error` is nothing held.** The tool could not be started. The
 *    finish follows it, and whoever still wants the tool held asks
 *    again.
 * 3. **The finish is the hold's end**, whoever ended it: the client,
 *    by the hold's cancel; or the civilization by itself, the tool's run
 *    having ended under the hold. A finish with nothing before it is
 *    a hold the civilization did not serve.
 */
export const Frame = z.union([
  /** The tool runs and is held: rule 1. Tag `0`. */
  z.literal("held"),
  /** The tool could not be started, and nothing is held: rule 2. Tag `1`. See `shared.error.Error` for why it says so little. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

/** Tag for `held`. */
const HELD = 0;

/** Tag for `error`. */
const ERROR = 1;

/**
 * A frame out of its payload: the tag byte, and — for the error alone
 * — that variant's own JSON, parsed as what the tag promised. A tag
 * that is neither of this frame's two is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case HELD:
      return "held";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
