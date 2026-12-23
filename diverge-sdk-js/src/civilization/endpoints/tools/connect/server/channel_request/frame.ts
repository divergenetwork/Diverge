// What a server's channel request frame carries on a connect.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { AccountAgent } from "../../../../../../shared/mcp/attestation/account_agent.js";
import * as request from "../../../../agents/message/client/request/message.js";

/**
 * One thing a tool asks the agent a connect is held for: an
 * `agents.message` request, put by the tool's own container to the
 * civilization that runs it and carried here, with whom it is for said the
 * way the connect said it. The rules:
 *
 * 1. **Served as a message request is.** The civilization that holds the
 *    connect checks the content against the agent's image, gives the
 *    message its place in the agent's order as it reads it, admits
 *    it, and answers on this channel exactly what it would answer the
 *    request on a scope: its fate, or — watched — what the agent's
 *    log took of it. See `agents.message.server.response.Frame`.
 * 2. **For the connect's own agent.** `agent` is the agent the
 *    connect was opened for. A request naming any other is answered
 *    `not_connected` and reaches nobody.
 * 3. **No grant is judged.** The connect held for the agent is what
 *    allows the tool to ask it.
 * 4. **Its `id` is the asking civilization's**, minted for this one
 *    message, and is what a `MessageCancel` names. A channel's number
 *    is each hop's own where the connect is relayed, so it names
 *    nothing end to end.
 */
export const Message = z.intersection(
  z.intersection(
    z.object({
      /** The message, among everything this connect carries: rule 4. */
      id: z.string(),
      /** Whom it is for: rule 2. */
      agent: AccountAgent,
    }),
    /** What is asked: its `type`, and that kind's members. */
    request.Message,
  ),
  z.object({
    /** Whether to watch, as a message request's `watch` says. */
    watch: z.boolean().optional(),
  }),
);
export type Message = z.infer<typeof Message>;

/**
 * The tool wants no more of what a watched message answers: its own
 * request was cancelled, or its container is gone. The rules:
 *
 * 1. **Of the watch, never of the message.** Nothing takes a message
 *    back: it goes to the agent, or has, as though unwatched.
 * 2. **By the message's `id`.** The civilization that holds the connect
 *    stops watching for that message and finishes its channel; what
 *    it had already answered precedes the finish.
 * 3. **Nothing for what is over.** An `id` that names no message
 *    still being answered changes nothing.
 * 4. **Not the wire's cancel.** The wire's own cancels go from a
 *    client to its server — see `wire/cancel.ts` — and this goes the
 *    other way, so it is a request of this endpoint's own: it needs
 *    room as any channel request does, and is acted on by whoever
 *    serves the connect's asks.
 */
export const MessageCancel = z.object({
  /** The message: its `id`, as its `Message` carried it. */
  id: z.string(),
});
export type MessageCancel = z.infer<typeof MessageCancel>;

/**
 * What the civilization that runs a tool asks, over a connect held for an
 * agent, of the civilization that holds it.
 *
 * A payload leads with one byte saying which, and JSON follows it.
 *
 * | tag | asks | answered by |
 * |-----|------|-------------|
 * | `0` | `message`: a `Message` | what an `agents.message` answers, frame for frame, then the finish |
 * | `1` | `message_cancel`: a `MessageCancel` | a bare finish |
 */
export type Frame =
  /** The tool asks the agent something. Tag `0`. */
  | { readonly message: Message }
  /** The tool wants no more of a message's watch. Tag `1`. */
  | { readonly message_cancel: MessageCancel };

/** Tag for `message`. */
const MESSAGE = 0;

/** Tag for `message_cancel`. */
const MESSAGE_CANCEL = 1;

/** A tag, then that variant's own JSON. */
export function encode(frame: Frame): Uint8Array {
  if ("message" in frame) {
    return tagged(MESSAGE, json(Message, frame.message));
  }
  return tagged(MESSAGE_CANCEL, json(MessageCancel, frame.message_cancel));
}

/**
 * An ask out of its payload: the tag byte, then the variant's own
 * JSON, parsed as what the tag promised. A tag that is neither of
 * this frame's two is the `unexpected_tag` error.
 */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case MESSAGE:
      return { message: Message.parse(jsonOf(rest)) };
    case MESSAGE_CANCEL:
      return { message_cancel: MessageCancel.parse(jsonOf(rest)) };
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
