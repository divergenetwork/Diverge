// The frames a client sends.

import { AUTH, CHANNEL_REQUEST, CHANNEL_RESPONSE, CHANNEL_RESPONSE_FINISH, CREDIT, REQUEST } from "./kind.js";
import { joinHeader, splitHeader } from "./header.js";
import { FrameError } from "./error.js";

/**
 * One frame as a client sends it. A client sends six of the eight
 * types: an auth frame, in the handshake; a request that opens a
 * scope; the three channel frames — a channel it opens inside a
 * scope, and the responses and finish on a channel the SERVER opened,
 * whose number is quoted from the server's request rather than
 * chosen; and a credit. The payload is written as given, tag and all:
 * this layer does not know what a request says.
 *
 * `2` and `3` are the scope-level replies — the answer on channel `0`
 * and the finish — and a client sends neither. Leaving the numbers
 * unused rather than closing up keeps one number meaning one thing in
 * both directions.
 */
export type ClientFrame =
  | { readonly kind: "auth"; readonly payload: Uint8Array }
  | { readonly kind: "request"; readonly scope: number; readonly payload: Uint8Array }
  | { readonly kind: "channel_request"; readonly scope: number; readonly channel: number; readonly payload: Uint8Array }
  | { readonly kind: "channel_response"; readonly scope: number; readonly channel: number; readonly payload: Uint8Array }
  | { readonly kind: "channel_response_finish"; readonly scope: number; readonly channel: number }
  | { readonly kind: "credit"; readonly scope: number; readonly channel: number; readonly credit: number };

/** The frame's bytes: the header, then the payload if it has one. */
export function encodeClientFrame(frame: ClientFrame): Uint8Array {
  switch (frame.kind) {
    case "auth":
      return joinHeader(AUTH, 0, 0, frame.payload);
    case "request":
      return joinHeader(REQUEST, frame.scope, 0, frame.payload);
    case "channel_request":
      return joinHeader(CHANNEL_REQUEST, frame.scope, frame.channel, frame.payload);
    case "channel_response":
      return joinHeader(CHANNEL_RESPONSE, frame.scope, frame.channel, frame.payload);
    case "channel_response_finish":
      return joinHeader(CHANNEL_RESPONSE_FINISH, frame.scope, frame.channel);
    case "credit":
      return joinHeader(CREDIT, frame.scope, frame.channel, Uint8Array.of(frame.credit));
  }
}

/**
 * Read one client frame out of a whole message, as a server does. The
 * payload is a view into `bytes`. A `response` or its finish from a
 * client is a type this side does not read, and decoding one is the
 * `unknown_type` error, as is any byte past seven; a credit with no
 * byte of payload is `truncated`.
 */
export function decodeClientFrame(bytes: Uint8Array): ClientFrame {
  const { type, scope, channel, payload } = splitHeader(bytes);
  switch (type) {
    case AUTH:
      return { kind: "auth", payload };
    case REQUEST:
      return { kind: "request", scope, payload };
    case CHANNEL_REQUEST:
      return { kind: "channel_request", scope, channel, payload };
    case CHANNEL_RESPONSE:
      return { kind: "channel_response", scope, channel, payload };
    case CHANNEL_RESPONSE_FINISH:
      return { kind: "channel_response_finish", scope, channel };
    case CREDIT: {
      const credit = payload[0];
      if (credit === undefined) {
        throw new FrameError("truncated");
      }
      return { kind: "credit", scope, channel, credit };
    }
    default:
      throw new FrameError("unknown_type", type);
  }
}
