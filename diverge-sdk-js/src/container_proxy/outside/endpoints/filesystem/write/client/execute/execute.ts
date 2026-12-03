// Opening the scope, streaming the content, and hearing the answer.

import { CHUNK_SIZE } from "../../../../../../../index.js";
import type { Error as Refusal } from "../../../../../../../shared/error.js";
import { decodeServerFrame } from "../../../../../../../wire/frame/server.js";
import type { Handle } from "../../../../../../../wire/client/handle.js";
import type { Scope } from "../../../../../../../wire/client/scope.js";
import { answer as envelope, open } from "../../../../../client/opening.js";
import * as content from "../channel_response/content.js";
import * as request from "../request/frame.js";
import * as response from "../../server/response/frame.js";
import { ExecuteError } from "./error.js";

/**
 * The content of a write: pieces of the file, in order, or an error
 * in place of the rest — the Rust's stream of `Result<Bytes, Error>`.
 */
export type Content = AsyncIterable<Uint8Array | { readonly error: Refusal }> | Iterable<Uint8Array | { readonly error: Refusal }>;

/**
 * Write `content` to the file at the frame's `path`, as components
 * from the container's root, and wait for the proxy to say it landed.
 *
 * The content travels on a channel the PROXY opens — only a responder
 * can finish a channel — so this waits for that channel, answers it
 * with the content in pieces of at most `CHUNK_SIZE`, finishes it, and
 * then reads the scope's answer: `written` resolves; an error is
 * `refused`, the proxy's own words. A proxy that answers before asking
 * for the content — a missing parent, a destination it cannot replace
 * — is read the same way, and the content is not sent. The rules:
 *
 * 1. The content is sent while the answer is listened for: a proxy
 *    that fails the write mid-way answers at once, and that answer is
 *    the outcome the sending stops at.
 * 2. A second channel the proxy opens on the scope is one this end
 *    cannot serve, and is finished with nothing before the finish.
 * 3. A piece of `content` that is an error — or the content throwing,
 *    its error the thrown value's message — is the write abandoned:
 *    the error goes to the proxy as the content channel's own, the
 *    channel finishes, and this rejects with `content` without
 *    waiting for the proxy, which discards what it wrote.
 */
export async function execute(handle: Handle, frame: request.Frame, source: Content): Promise<void> {
  const opened = await open(handle, () => request.encode(frame));
  if ("failure" in opened) {
    throw new ExecuteError(opened.failure, opened.cause);
  }
  const { scope } = opened;
  // The one answer, whenever it comes: listened for from the start.
  let heard = false;
  const answered = scope.responseReceiver.next().then((bytes) => {
    heard = true;
    return bytes;
  });
  try {
    const channel = await contentChannel(scope, answered);
    if (channel === undefined) {
      return read(await answered);
    }
    // Rule 1.
    let stop = false;
    const sending = send(handle, scope.scope, channel, source, () => stop);
    const first = await Promise.race([sending.then(() => "sent" as const), answered.then((bytes) => ({ bytes }))]);
    if (first !== "sent") {
      stop = true;
      void sending.catch(() => undefined);
      return read(first.bytes);
    }
    // Rule 2.
    while (scope.requestReceiver.depth > 0) {
      const bytes = await scope.requestReceiver.next();
      const stray = bytes === undefined ? undefined : strayChannel(bytes);
      if (stray !== undefined) {
        await handle.sendChannelResponseFinish(scope.scope, stray).catch(() => undefined);
      }
    }
    return read(await answered);
  } finally {
    scope.requestReceiver.letGo();
    // Heard, the answer leaves nothing but the finish, taken and let go
    // of; unheard, the write is given up and its cancel goes.
    if (heard) {
      scope.responseReceiver.disarm();
    } else {
      scope.responseReceiver.letGo();
    }
  }
}

/** The scope's answer: the file landed, or why not. */
function read(bytes: Uint8Array | undefined): void {
  const first = envelope(bytes);
  if ("failure" in first) {
    throw new ExecuteError(first.failure, first.cause);
  }
  let frame: response.Frame;
  try {
    frame = response.decode(first.payload);
  } catch (cause) {
    throw new ExecuteError("response", cause);
  }
  if (frame !== "written") {
    throw new ExecuteError("refused", undefined, frame.error);
  }
}

/** The number of the channel a channel request opened, or `undefined` for anything else. */
function strayChannel(bytes: Uint8Array): number | undefined {
  try {
    const frame = decodeServerFrame(bytes);
    return frame.kind === "channel_request" ? frame.channel : undefined;
  } catch {
    return undefined;
  }
}

/**
 * The proxy's content channel, or `undefined` where its answer came
 * first. The ask carries nothing: the scope is the write.
 */
async function contentChannel(scope: Scope, answered: Promise<Uint8Array | undefined>): Promise<number | undefined> {
  const answer = answered.then(() => undefined);
  for (;;) {
    const asked = await Promise.race([scope.requestReceiver.next().then((bytes) => ({ bytes })), answer]);
    if (asked === undefined) {
      return undefined;
    }
    if (asked.bytes === undefined) {
      throw new ExecuteError("closed");
    }
    const channel = strayChannel(asked.bytes);
    if (channel !== undefined) {
      return channel;
    }
  }
}

/** The content, in pieces of at most `CHUNK_SIZE`, and the channel's finish; or the content's error as the channel's own. */
async function send(handle: Handle, scope: number, channel: number, source: Content, stopped: () => boolean): Promise<void> {
  const abandon = async (error: Refusal): Promise<never> => {
    await handle.sendChannelResponse(scope, channel, content.encode({ error })).catch(() => undefined);
    await handle.sendChannelResponseFinish(scope, channel).catch(() => undefined);
    throw new ExecuteError("content", undefined, error);
  };
  try {
    for await (const piece of source) {
      if (stopped()) {
        return;
      }
      if (!(piece instanceof Uint8Array)) {
        return await abandon(piece.error);
      }
      // An empty piece is no frame: there is nothing of it to send.
      for (let at = 0; at < piece.length; at += CHUNK_SIZE) {
        try {
          await handle.sendChannelResponse(scope, channel, content.encode({ body: piece.subarray(at, at + CHUNK_SIZE) }));
        } catch (cause) {
          throw new ExecuteError("send", cause);
        }
      }
    }
  } catch (cause) {
    if (cause instanceof ExecuteError) {
      throw cause;
    }
    return await abandon(cause instanceof globalThis.Error ? cause.message : String(cause));
  }
  try {
    await handle.sendChannelResponseFinish(scope, channel);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
}
