// One file, read out of the container.

import type { Answered } from "../../../../client/answered.js";
import type { ChannelStream } from "../../../../client/channel_stream.js";
import * as read from "../../server/channel_response/read/frame.js";
import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** The file's pieces in order until the finish; an `error` is the file not read, or not all of it. */
export const Read: Answered<Uint8Array, Refusal> = (payload) => {
  const frame = read.decode(payload);
  return "body" in frame ? { item: frame.body } : { refusal: frame.error };
};

/** A file's bytes, in pieces. */
export type ReadStream = ChannelStream<Uint8Array, Refusal>;
