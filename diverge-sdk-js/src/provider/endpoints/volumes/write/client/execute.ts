// Performing the exchange: one request, the content on the channel the
// provider opens, and the answer.

import { CHUNK_SIZE } from "../../../../../index.js";
import { decodeServerFrame } from "../../../../../wire/frame/server.js";
import type { Handle, Scope } from "../../../../../wire/client/index.js";
import type { Error as Refusal } from "../../../../../shared/error.js";
import * as channel_response from "./channel_response/index.js";
import * as request from "./request/index.js";
import * as response from "../server/response/index.js";

/** Why a write did not land. */
export type ExecuteErrorKind =
  | "send"
  | "request"
  | "content"
  | "closed"
  | "frame"
  | "unanswered"
  | "misrouted"
  | "response"
  | "mounted"
  | "fuse_served"
  | "held"
  | "unsupported"
  | "refused"
  | "source";

/**
 * A write that did not land: the request not encoding or not sending;
 * a content frame not encoding; the connection ending first; a frame
 * that would not read, or that does not belong; the provider finishing
 * the scope without answering; an answer that is not a write's; the
 * provider's refusal — `refused` carrying its error as `refusal`; or
 * the content's own source failing, `source`, whose error was sent on
 * the channel and is carried as `refusal`.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's error, on `refused`; the source's, on `source`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the volume write did not land: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/**
 * A file's content, as a caller supplies it: the whole of it at once,
 * or pieces as they come, each sent as it arrives, sliced to
 * `CHUNK_SIZE` where it is larger. A throw from the pieces is the
 * source failing: its message goes out as the channel's error, and
 * the write is abandoned.
 */
export type Content = Uint8Array | AsyncIterable<Uint8Array>;

/**
 * Write one file into a volume: send the request, wait for the
 * provider's ask for the content — or its answer first, a refusal —
 * stream `content` on the channel it opened, and read the answer.
 *
 * The content is sent while the answer is listened for: a provider
 * that fails the write midway answers at once, and that answer is the
 * outcome the sending stops at. A second channel the provider opens on
 * the scope is one this end cannot serve, and is answered with the
 * finish alone. Resolves when the file landed; every other outcome is
 * an `ExecuteError`. An outcome reached without the answer lets go of
 * the scope, which sends the write's cancel.
 */
export async function execute(handle: Handle, frame: request.Frame, content: Content): Promise<void> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new ExecuteError("request", cause);
  }
  let scope: Scope;
  try {
    scope = await handle.sendRequest(payload);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
  let answered = false;
  try {
    await exchange(handle, scope, content);
    answered = true;
  } finally {
    scope.requestReceiver.letGo();
    if (answered) {
      scope.responseReceiver.disarm();
    } else {
      scope.responseReceiver.letGo();
    }
  }
}

/** The ask, the content, and the answer, in the order they come. */
async function exchange(handle: Handle, scope: Scope, content: Content): Promise<void> {
  let answers = scope.responseReceiver.next();
  // The provider's ask for the content, or its answer first.
  let channel: number | undefined;
  while (channel === undefined) {
    const arrived = await Promise.race([
      scope.requestReceiver.next().then((bytes) => ({ side: "ask" as const, bytes })),
      answers.then((bytes) => ({ side: "answer" as const, bytes })),
    ]);
    if (arrived.bytes === undefined) {
      throw new ExecuteError("closed");
    }
    if (arrived.side === "answer") {
      return answer(arrived.bytes);
    }
    try {
      const envelope = decodeServerFrame(arrived.bytes);
      if (envelope.kind === "channel_request") {
        channel = envelope.channel;
      }
    } catch {
      // Passed over: only a channel request is an ask.
    }
  }
  // The content, while the answer is listened for.
  const stop = { stopped: false };
  const sending = send(handle, scope.scope, channel, content, stop).then(() => ({ side: "sent" as const }));
  // Settled by the race, or, where the answer wins it, by nobody.
  sending.catch(() => undefined);
  const first = await Promise.race([sending, answers.then((bytes) => ({ side: "answer" as const, bytes }))]);
  if (first.side === "answer") {
    stop.stopped = true;
    if (first.bytes === undefined) {
      throw new ExecuteError("closed");
    }
    return answer(first.bytes);
  }
  // Any channel the provider opens from here is one this end cannot
  // serve: its finish, with nothing before it.
  void strays(handle, scope);
  const bytes = await answers;
  if (bytes === undefined) {
    throw new ExecuteError("closed");
  }
  return answer(bytes);
}

/** Every further ask on the scope answered with the finish alone, until the scope's requests end. */
async function strays(handle: Handle, scope: Scope): Promise<void> {
  for (;;) {
    const bytes = await scope.requestReceiver.next();
    if (bytes === undefined) {
      return;
    }
    try {
      const envelope = decodeServerFrame(bytes);
      if (envelope.kind === "channel_request") {
        await handle.sendChannelResponseFinish(scope.scope, envelope.channel);
      }
    } catch {
      // Nobody to tell.
    }
  }
}

/**
 * Every piece of `content`, each sliced to `CHUNK_SIZE`, as the
 * channel's bodies, then the finish; a source that throws sends its
 * error and the finish, and is the `source` error.
 */
async function send(handle: Handle, scope: number, channel: number, content: Content, stop: { stopped: boolean }): Promise<void> {
  try {
    for await (const piece of content instanceof Uint8Array ? [content] : content) {
      for (let at = 0; at < piece.length; at += CHUNK_SIZE) {
        if (stop.stopped) {
          return;
        }
        const body = piece.subarray(at, Math.min(at + CHUNK_SIZE, piece.length));
        let bytes: Uint8Array;
        try {
          bytes = channel_response.encode({ body });
        } catch (cause) {
          throw new ExecuteError("content", cause);
        }
        try {
          await handle.sendChannelResponse(scope, channel, bytes);
        } catch (cause) {
          throw new ExecuteError("send", cause);
        }
      }
    }
  } catch (error) {
    if (error instanceof ExecuteError) {
      throw error;
    }
    const refusal: Refusal = error instanceof Error ? error.message : String(error);
    try {
      await handle.sendChannelResponse(scope, channel, channel_response.encode({ error: refusal }));
    } catch {
      // The connection is gone; the finish below fails the same.
    }
    try {
      await handle.sendChannelResponseFinish(scope, channel);
    } catch {
      // Nobody to tell.
    }
    throw new ExecuteError("source", error, refusal);
  }
  try {
    await handle.sendChannelResponseFinish(scope, channel);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
}

/** The answer, read: the file landed, or why not. */
function answer(bytes: Uint8Array): void {
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    throw new ExecuteError("frame", cause);
  }
  switch (envelope.kind) {
    case "response":
      break;
    case "response_finish":
      throw new ExecuteError("unanswered");
    default:
      throw new ExecuteError("misrouted");
  }
  let frame: response.Frame;
  try {
    frame = response.decode(envelope.payload);
  } catch (cause) {
    throw new ExecuteError("response", cause);
  }
  if (frame === "written") {
    return;
  }
  if (typeof frame === "string") {
    throw new ExecuteError(frame);
  }
  throw new ExecuteError("refused", undefined, frame.error);
}
