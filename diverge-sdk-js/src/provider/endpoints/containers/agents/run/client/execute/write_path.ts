// One file, written into the container: the confirmation.

import type { Answered } from "../../../../client/answered.js";
import * as write_path from "../../server/channel_response/write_path/frame.js";
import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** The file is at the path, once; or the `error` that it is not. */
export const WritePath: Answered<void, Refusal> = (payload) => {
  const frame = write_path.decode(payload);
  return "error" in frame ? { refusal: frame.error } : { item: undefined };
};
