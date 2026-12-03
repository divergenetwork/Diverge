// One command, run in the container.

import type { Answered } from "../../../../client/answered.js";
import type { ChannelStream } from "../../../../client/channel_stream.js";
import * as exec from "../../server/channel_response/exec/frame.js";
import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** How an exec channel's responses are read: every frame of the command's stream an item, its `error` among them, and the finish the end. */
export const Exec: Answered<exec.Owned, Refusal> = (payload) => ({ item: exec.decode(payload) });

/** A command's stream, as the provider relays it. */
export type ExecStream = ChannelStream<exec.Owned, Refusal>;
