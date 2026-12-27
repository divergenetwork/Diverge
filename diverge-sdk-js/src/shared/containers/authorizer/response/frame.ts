// The answer, or why there is none.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../wire/decode.js";
import { json, tagged } from "../../../../wire/encode.js";
import { Error } from "../../../error.js";
import { Answer } from "./answer.js";

/**
 * The program's answer, or why it gave none. A payload leads with one
 * byte saying which, and the rest is that variant's own JSON.
 */
export const Frame = z.union([
  /** What the program said. Tag `0`. */
  z.strictObject({ answer: Answer }),
  /** It said nothing that can be read as an answer, and this is why. Tag `1`. */
  z.strictObject({ error: Error }),
]);
export type Frame = z.infer<typeof Frame>;

const ANSWER = 0;
const ERROR = 1;

/** A tag, then the variant's own JSON. */
export function encode(frame: Frame): Uint8Array {
  return "answer" in frame ? tagged(ANSWER, json(Answer, frame.answer)) : tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ANSWER:
      return { answer: Answer.parse(jsonOf(rest)) };
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
