// The daemon, reached through the proxy.

import { cancels } from "../../daemon/endpoints/cancels.js";
import { Connection } from "../../wire/connection.js";
import { encodeClientFrame } from "../../wire/frame/client.js";
import type { Handle } from "../../wire/client/handle.js";
import { Registry } from "../../wire/client/registry.js";
import { Router } from "../../wire/client/router.js";
import { SocketHandle } from "../../wire/client/socket_handle.js";
import { Error } from "./error.js";
import { url } from "./inside_port.js";

/** The path the proxy serves the daemon protocol on. */
const DAEMON = "/daemon";

/** Where the program dials the daemon: the proxy, on the loopback. */
export function daemonUrl(): string {
  return url(DAEMON, "ws");
}

/**
 * Dial the daemon through the proxy, and hold the connection.
 *
 * What comes back is a `Handle` of the daemon protocol's own wire, on
 * which every endpoint's `client.execute` under `daemon.endpoints`
 * runs as it would for any client: the program mints scopes and
 * channels, the daemon answers, and the proxy carries every frame
 * between them. No credential is presented and none is asked for — the
 * connection is served under the permissions the container's program
 * declared in its `register` answer, and the proxy is the trust
 * boundary — so there is no handshake, and the first frame on the
 * socket is the first request. The router that reads the socket runs
 * on its own until the socket closes. Either kind of container dials
 * it: an agent container's program and a tool container's alike.
 *
 * A program may dial more than once; each connection is its own, with
 * scopes of its own.
 */
export async function dialDaemon(): Promise<Handle> {
  let connection: Connection;
  try {
    connection = await Connection.open(daemonUrl());
  } catch (cause) {
    throw new Error("daemon_dial", cause);
  }
  // A credit lost to a socket that is closing is nothing: the
  // connection is over for every stream it would have paced.
  const registry = new Registry((scope, channel, credit) => {
    try {
      connection.send(encodeClientFrame({ kind: "credit", scope, channel, credit }));
    } catch {
      return;
    }
  });
  void new Router(connection, registry).run();
  return new SocketHandle(connection, registry, cancels);
}
