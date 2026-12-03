// One file, copied into another container: the confirmation.

import type { Answered } from "../../../../client/answered.js";
import * as transfer from "../../server/channel_response/transfer/frame.js";
import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** The file is at the destination in the other container, once; or the `error` that it is not. */
export const Transfer: Answered<void, Refusal> = (payload) => {
  const frame = transfer.decode(payload);
  return "error" in frame ? { refusal: frame.error } : { item: undefined };
};
