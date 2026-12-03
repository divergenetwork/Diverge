// Sending an answer's frames, and its finish.

import { CHUNK_SIZE } from "../../../../../index.js";
import type { Handle } from "../../../../../wire/client/handle.js";
import type { Content } from "../writes.js";

/**
 * An answer that ended before its finish: the frame would not encode,
 * or the write failed. Nothing to report — the provider reads the
 * channel's end — so nothing is carried.
 */
export class Stop extends Error {
  constructor(cause?: unknown) {
    super("the answer stopped before its finish", cause === undefined ? undefined : { cause });
    this.name = "Stop";
  }
}

/** One channel response, already encoded; `undefined` is a frame that would not encode. */
export async function respond(handle: Handle, scope: number, channel: number, bytes: Uint8Array | undefined): Promise<void> {
  if (bytes === undefined) {
    throw new Stop();
  }
  try {
    await handle.sendChannelResponse(scope, channel, bytes);
  } catch (cause) {
    throw new Stop(cause);
  }
}

/**
 * Content as adjacent frames of at most `CHUNK_SIZE` each, `frame`
 * encoding every piece. An empty content sends nothing: the frames
 * are the bytes, and no bytes is no frame.
 */
export async function respondPieces(
  handle: Handle,
  scope: number,
  channel: number,
  content: Uint8Array,
  frame: (piece: Uint8Array) => Uint8Array | undefined,
): Promise<void> {
  for (let at = 0; at < content.length; at += CHUNK_SIZE) {
    await respond(handle, scope, channel, frame(content.subarray(at, at + CHUNK_SIZE)));
  }
}

/** The finish: the answer complete. */
export async function finish(handle: Handle, scope: number, channel: number): Promise<void> {
  try {
    await handle.sendChannelResponseFinish(scope, channel);
  } catch (cause) {
    throw new Stop(cause);
  }
}

/** Content's pieces in order: the one piece of a whole content, or each piece as it comes. */
export async function* pieces(content: Content): AsyncGenerator<Uint8Array> {
  if (content instanceof Uint8Array) {
    yield content;
    return;
  }
  yield* content;
}
