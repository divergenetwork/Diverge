// One frame off a channel this end opened, read for what it is.

import { decodeClientFrame } from "../frame/client.js";

/** What one frame on a server-opened channel means: a response's payload, a view into the frame; or the finish, the channel over. */
export type Answer = { readonly kind: "frame"; readonly payload: Uint8Array } | { readonly kind: "finish" };

/**
 * Read a frame the session routed onto a server-opened channel.
 * `undefined` for a frame that is not a channel response at all — the
 * session routes by header, so nothing else should arrive, and one
 * that does is dropped rather than read as something it is not.
 */
export function answer(bytes: Uint8Array): Answer | undefined {
  let frame;
  try {
    frame = decodeClientFrame(bytes);
  } catch {
    return undefined;
  }
  switch (frame.kind) {
    case "channel_response":
      return { kind: "frame", payload: frame.payload };
    case "channel_response_finish":
      return { kind: "finish" };
    default:
      return undefined;
  }
}
