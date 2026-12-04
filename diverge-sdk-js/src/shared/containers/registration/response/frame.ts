// What a caller answers on a registration channel.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../wire/decode.js";
import { json, tagged } from "../../../../wire/encode.js";
import { Error } from "../../../error.js";

/**
 * Deployed, or not: the whole answer to a registration request, one
 * frame, then the finish.
 *
 *     [0]                  deployed: every dependency runs
 *     [1][error JSON …]    not deployed, and why
 */
export const Frame = z.union([
  /** Every dependency runs. Tag `0`, and nothing after it. */
  z.literal("deployed"),
  /** Something did not, and this says why. Tag `1`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

/** Tag for `deployed`. */
export const DEPLOYED = 0;
/** Tag for `error`. */
export const ERROR = 1;

/** A tag, and — for the error alone — its JSON. */
export function encode(frame: Frame): Uint8Array {
  return frame === "deployed" ? tagged(DEPLOYED) : tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case DEPLOYED:
      return "deployed";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
