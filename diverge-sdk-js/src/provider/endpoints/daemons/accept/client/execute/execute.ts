// Accepting connections from other daemons, through the provider.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { Receiver } from "../../../../../../wire/client/receiver.js";
import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import type { Error as Refusal } from "../../../../../../shared/error.js";
import type { Connection } from "../../../../../../shared/daemons/connection.js";
import * as daemons_client from "../../../../../../shared/daemons/client.js";
import type { Acceptor } from "../../../../../client/acceptor.js";
import * as announced from "../../server/channel_request/index.js";
import * as response from "../../server/response/index.js";
import * as channel_request from "../channel_request/index.js";
import * as request from "../request/index.js";
import { Accepting } from "./accepting.js";

/** Why an accept never opened. */
export type ExecuteErrorKind =
  | "send"
  | "closed"
  | "frame"
  | "unanswered"
  | "misrouted"
  | "response"
  | "provider"
  | "already_open"
  | "unsupported";

/**
 * An accept that never opened: the request never went out; the
 * connection ended first; a frame that could not be read; the scope
 * finished with no answer; a frame that does not belong on the main
 * stream; an answer that did not parse; the provider's error, carried
 * as `refusal`; or one of the two refusals.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's error, on `provider`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the accept did not open: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/**
 * Accept connections from other daemons through the provider, each
 * handed to `acceptor`.
 *
 * The request goes out and the scope's first frame decides: the
 * identity the daemon accepts under, a refusal, or a failure. On the
 * identity, the provider's announcements — one channel per
 * connection — are answered on their own from then on, each by asking
 * `acceptor` for it:
 *
 * 1. **Declined.** `undefined` back finishes the provider's half with
 *    nothing: the connector is refused.
 * 2. **Taken.** Otherwise the daemon's own half opens, quoting the
 *    connection's id. What arrives on it — everything the connector
 *    sends — goes to the acceptor in order; what the acceptor sends
 *    goes out on the provider's half in order.
 * 3. **Hung up.** The acceptor's messages ending, or the connector's
 *    half ending, finishes the provider's half.
 * 4. **Unreadable.** An announcement whose payload does not decode is
 *    finished with nothing.
 */
export async function execute(handle: Handle, acceptor: Acceptor): Promise<Accepting> {
  let scope;
  try {
    scope = await handle.sendRequest(request.encode({}));
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
  const bytes = await scope.responseReceiver.next();
  if (bytes === undefined) {
    throw new ExecuteError("closed");
  }
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    scope.responseReceiver.letGo();
    throw new ExecuteError("frame", cause);
  }
  if (envelope.kind === "response_finish") {
    throw new ExecuteError("unanswered");
  }
  if (envelope.kind !== "response") {
    scope.responseReceiver.letGo();
    throw new ExecuteError("misrouted");
  }
  let frame: response.Frame;
  try {
    frame = response.decode(envelope.payload);
  } catch (cause) {
    scope.responseReceiver.letGo();
    throw new ExecuteError("response", cause);
  }
  if (frame === "already_open" || frame === "unsupported") {
    throw new ExecuteError(frame);
  }
  if ("error" in frame) {
    throw new ExecuteError("provider", undefined, frame.error);
  }
  void announcements(scope.requestReceiver, handle, scope.scope, acceptor);
  return new Accepting(frame.accepting.identity, handle, scope.scope, scope.responseReceiver);
}

/** Every announcement on the scope, each answered on its own. */
async function announcements(requests: Receiver<Uint8Array>, handle: Handle, scope: number, acceptor: Acceptor): Promise<void> {
  for (;;) {
    const bytes = await requests.next();
    if (bytes === undefined) {
      return;
    }
    let frame;
    try {
      frame = decodeServerFrame(bytes);
    } catch {
      continue;
    }
    if (frame.kind !== "channel_request") {
      continue;
    }
    let connection: Connection;
    try {
      connection = announced.decode(frame.payload);
    } catch {
      void finish(handle, scope, frame.channel);
      continue;
    }
    void connectionAnswer(handle, scope, frame.channel, connection, acceptor);
  }
}

/** The provider's half finished, and a failure to send it nothing: the connection is gone. */
async function finish(handle: Handle, scope: number, channel: number): Promise<void> {
  try {
    await handle.sendChannelResponseFinish(scope, channel);
  } catch {
    return;
  }
}

/** One connection: asked of the acceptor, then carried both ways until either ends. */
async function connectionAnswer(handle: Handle, scope: number, channel: number, connection: Connection, acceptor: Acceptor): Promise<void> {
  const connectionId = connection.connection_id;
  const fromConnector = new Receiver<daemons_client.Owned>();
  let fromDaemon: AsyncIterable<Uint8Array> | undefined;
  try {
    fromDaemon = await acceptor.accept(connection, fromConnector);
  } catch {
    fromDaemon = undefined;
  }
  if (fromDaemon === undefined) {
    await finish(handle, scope, channel);
    return;
  }
  let own;
  try {
    own = await handle.sendChannelRequest(scope, channel_request.encode({ connection: { connection_id: connectionId } }));
  } catch {
    await finish(handle, scope, channel);
    return;
  }
  const responses = own.responseReceiver;
  // The connector's half, into the acceptor: each channel response's
  // payload as it is, until the half's finish or anything else.
  const forward = (async () => {
    for (;;) {
      const bytes = await responses.next();
      if (bytes === undefined) {
        break;
      }
      let frame;
      try {
        frame = decodeServerFrame(bytes);
      } catch {
        break;
      }
      if (frame.kind !== "channel_response") {
        break;
      }
      fromConnector.push(daemons_client.of(frame.payload));
    }
    fromConnector.close();
    return "forward" as const;
  })();
  // The acceptor's messages, out on the provider's half, until they
  // end, a send fails, or the connector's half ends first.
  const iterator = fromDaemon[Symbol.asyncIterator]();
  let joined = false;
  for (;;) {
    const next = await Promise.race([iterator.next(), forward]);
    if (next === "forward") {
      joined = true;
      void iterator.return?.();
      break;
    }
    if (next.done === true) {
      break;
    }
    try {
      await handle.sendChannelResponse(scope, channel, next.value);
    } catch {
      void iterator.return?.();
      break;
    }
  }
  await finish(handle, scope, channel);
  if (!joined) {
    await forward;
  }
}

