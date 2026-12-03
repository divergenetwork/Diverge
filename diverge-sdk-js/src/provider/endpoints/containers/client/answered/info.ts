// What the arguments may be: the image's own word.

import type { Answered } from "../answered.js";
import type { Document } from "../../../../../shared/containers/info/document.js";
import { MAX_BYTES } from "../../../../../shared/containers/info/limit.js";
import * as info from "../../../../../shared/containers/info/response/frame.js";
import type { Error as Refusal } from "../../../../../shared/error.js";

/**
 * The image's `/.diverge/DIVERGE.md`, parsed, once — `undefined` when
 * the image ships none, which is a fact about the image and not a
 * refusal — or the provider's refusal: the file could not be read, is
 * not a document, or is larger than `MAX_BYTES`, which is refused in
 * this side's own words, of kind `info`.
 */
export const Info: Answered<Document | undefined, Refusal> = (payload) => {
  const answer = info.decode(payload);
  if (answer === "missing") {
    return { item: undefined };
  }
  if (answer === "too_large") {
    return { refusal: { kind: "info", error: `the image's document is larger than ${MAX_BYTES} bytes` } };
  }
  if ("error" in answer) {
    return { refusal: answer.error };
  }
  return { item: answer.info };
};
