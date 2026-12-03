// Connecting to another daemon, and carrying the connection.

import type { Handle } from "../../../../../../wire/client/handle.js";
import { Receiver } from "../../../../../../wire/client/receiver.js";
import { Registry } from "../../../../../../wire/client/registry.js";
import { Router } from "../../../../../../wire/client/router.js";
import { SocketHandle } from "../../../../../../wire/client/socket_handle.js";
import { Connection } from "../../../../../../wire/connection.js";
import { encodeClientFrame } from "../../../../../../wire/frame/client.js";
import { decodeServerFrame } from "../../../../../../wire/frame/server.js";
import { connect } from "../../../../../../wire/handshake/connect.js";
import type { Authenticator } from "../../../../../../wire/handshake/authenticator.js";
import { cancels } from "../../../../../../daemon/endpoints/cancels.js";
import type { Error as Refusal } from "../../../../../../shared/error.js";
import * as response from "../../server/response/index.js";
import * as request from "../request/index.js";
import { Connected } from "./connected.js";

/** The address the acceptor is judged as: it is not known here. */
const UNSPECIFIED = "0.0.0.0";

/** Why a connection never opened. */
export type ExecuteErrorKind =
  | "send"
  | "request"
  | "closed"
  | "frame"
  | "unanswered"
  | "misrouted"
  | "response"
  | "provider"
  | "unsupported"
  | "handshake";

/**
 * A connection that never opened: the request never went out, or
 * would not encode; the connection ended first; a frame that could
 * not be read; the scope finished with no answer; a frame that does
 * not belong first on the main stream; an answer that did not parse;
 * the provider's refusal, carried as `refusal` — no daemon accepts
 * under the identity, or it declined; `unsupported`; or the relayed
 * connection's handshake not completing.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The provider's error, on `provider`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the connect did not open: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/**
 * Connect to another daemon through the provider, and hold the
 * connection.
 *
 * The request goes out, the main stream's first frame decides — the
 * connection open, the provider's error, or a finish with nothing
 * before it — and then the connection is a local `Connection` of this
 * end's, split into the frame-level client's router and handle as a
 * socket would be: every response after the first is a server frame
 * of the acceptor's, fed to the router; every client frame the handle
 * writes is a channel response on the one channel the provider opens,
 * the first of which is waited for. Before the split, the
 * connection's handshake is made as its connector — this end's token
 * presented, the acceptor's verified, both through `authenticator`;
 * the acceptor's address is not known here, so it is judged as the
 * unspecified address. The handle speaks the daemon protocol, its
 * cancels `daemon.endpoints.cancels`.
 */
export async function execute(handle: Handle, frame: request.Frame, authenticator: Authenticator): Promise<Connected> {
  let payload: Uint8Array;
  try {
    payload = request.encode(frame);
  } catch (cause) {
    throw new ExecuteError("request", cause);
  }
  let scope;
  try {
    scope = await handle.sendRequest(payload);
  } catch (cause) {
    throw new ExecuteError("send", cause);
  }
  const fail = (error: ExecuteError): ExecuteError => {
    scope.responseReceiver.letGo();
    scope.requestReceiver.letGo();
    return error;
  };
  const bytes = await scope.responseReceiver.next();
  if (bytes === undefined) {
    throw fail(new ExecuteError("closed"));
  }
  let envelope;
  try {
    envelope = decodeServerFrame(bytes);
  } catch (cause) {
    throw fail(new ExecuteError("frame", cause));
  }
  if (envelope.kind === "response_finish") {
    throw fail(new ExecuteError("unanswered"));
  }
  if (envelope.kind !== "response") {
    throw fail(new ExecuteError("misrouted"));
  }
  let answer: response.Frame;
  try {
    answer = response.decode(envelope.payload);
  } catch (cause) {
    throw fail(new ExecuteError("response", cause));
  }
  if (answer === "unsupported") {
    throw fail(new ExecuteError("unsupported"));
  }
  if (typeof answer === "object" && "error" in answer) {
    throw fail(new ExecuteError("provider", undefined, answer.error));
  }
  if (answer !== "connected") {
    throw fail(new ExecuteError("misrouted"));
  }
  const incoming = new Receiver<Uint8Array>();
  const outgoing = new Receiver<Uint8Array>();
  const responses = scope.responseReceiver;
  void inward(responses, incoming);
  void outward(scope.requestReceiver, outgoing, handle, scope.scope);
  const connection = Connection.local(incoming, {
    send: (message) => outgoing.push(message),
    // Hanging up: the frames channel finished, and the scope let go
    // of, which sends its cancel.
    close: () => {
      outgoing.close();
      responses.letGo();
    },
  });
  let peer;
  try {
    peer = (await connect(connection, authenticator, UNSPECIFIED)).peer;
  } catch (cause) {
    connection.close();
    throw new ExecuteError("handshake", cause);
  }
  // A credit lost to a connection that is closing is nothing.
  const registry = new Registry((creditScope, channel, credit) => {
    try {
      connection.send(encodeClientFrame({ kind: "credit", scope: creditScope, channel, credit }));
    } catch {
      return;
    }
  });
  const router = new Router(connection, registry);
  const run = router.run();
  return new Connected(new SocketHandle(connection, registry, cancels), peer, run);
}

/**
 * Every response after the first, the acceptor's server frames, fed
 * to the router whole; the finish, or the connection going, ends the
 * feed, which ends the router.
 */
async function inward(responses: Receiver<Uint8Array>, incoming: Receiver<Uint8Array>): Promise<void> {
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
    if (frame.kind !== "response") {
      break;
    }
    let answer;
    try {
      answer = response.decode(frame.payload);
    } catch {
      continue;
    }
    if (typeof answer === "object" && "frame" in answer) {
      incoming.push(answer.frame);
    }
  }
  incoming.close();
}

/**
 * The one channel the provider opens, waited for; then every client
 * frame the handle writes, sent on it as a channel response, and the
 * channel finished when the handle is gone.
 */
async function outward(requests: Receiver<Uint8Array>, outgoing: Receiver<Uint8Array>, provider: Handle, scope: number): Promise<void> {
  let channel: number | undefined;
  while (channel === undefined) {
    const bytes = await requests.next();
    if (bytes === undefined) {
      return;
    }
    try {
      const frame = decodeServerFrame(bytes);
      if (frame.kind === "channel_request") {
        channel = frame.channel;
      }
    } catch {
      continue;
    }
  }
  for (;;) {
    const bytes = await outgoing.next();
    if (bytes === undefined) {
      break;
    }
    try {
      await provider.sendChannelResponse(scope, channel, bytes);
    } catch {
      return;
    }
  }
  try {
    await provider.sendChannelResponseFinish(scope, channel);
  } catch {
    return;
  }
}
