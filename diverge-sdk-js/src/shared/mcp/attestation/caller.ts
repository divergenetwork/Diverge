// Who a request came from.

import { z } from "zod";
import { Identity } from "../../identity.js";
import { Via } from "../../via.js";
import { Agent } from "./agent.js";
import { ConnectedAgent } from "./connected.js";
import { Tool } from "./tool.js";

/**
 * Who a request came from, as the daemon attests it on the request's
 * `_meta`, and in the `diverge.network` header of every frontend
 * request and every API request. Tagged by `kind`, four kinds, one
 * for each kind of requester a daemon has:
 *
 * 1. An agent, by its image and its key: the same caller whichever
 *    way the agent comes — an MCP call its container sent, or a
 *    connect, a frontend request or an API request it put to the
 *    daemon over its own daemon connection. It carries no scope.
 * 2. A client, by the identity its handshake established — as every
 *    `Creator.client` names the same client — and the scope's id —
 *    and, over a connect that stated one, the agent of the account's
 *    the connect is held for, as the account named it: see
 *    `ConnectedAgent`. Nothing more: not that agent's image, and not
 *    its name.
 * 3. A tool container of the daemon's, reaching the tool over its own
 *    daemon connection: the tool as the daemon attests one, and the
 *    scope's id.
 * 4. The public: whoever sent an HTTP request to a public URL the
 *    tool is exposed at. Nothing is known of it but the id of the one
 *    request, and the daemon judged no grant for it: what the public
 *    may do is the tool's program's to decide. It comes by a frontend
 *    request or an API request only.
 *
 * Nothing a caller says of itself is trusted: every member is the
 * daemon's own word, set in place of whatever the caller sent — but
 * for a client's `agent`, which is the account's word and is there as
 * such: the daemon vouches that the account said it when it opened
 * the connect, and for nothing it says. A client's and a tool's
 * `scope` is minted for the one connect, frontend or API scope the
 * call came on, so two scopes of one caller are two callers to a
 * tool, and two MCP sessions; an agent has none, and one session with
 * each tool.
 */
export const Caller = z.discriminatedUnion("kind", [
  /** An agent of the daemon's. */
  z.object({ kind: z.literal("agent"), ...Agent.shape }),
  /**
   * A client of the daemon's, calling over a connect, a frontend
   * request or an API request: the account the connection is, and the
   * scope's id, a random UUID the daemon minted for that one scope:
   * `{"kind":"client","identity":{"issuer":…,"subject":…},"scope":…}`,
   * with `"agent":{"template":…,"index":…}` beside them over a
   * connect that stated one.
   */
  z.object({
    kind: z.literal("client"),
    identity: Identity,
    /**
     * Whom the account asks for, where the connect, frontend or API
     * request came with a `via` — a connect relayed to this daemon
     * through others: see `Via`. Absent, itself. With `identity` and
     * `agent` it is what a tool names the agent by to message it.
     */
    via: Via.optional(),
    scope: z.string(),
    /**
     * The agent of the account's the connect is held for, where the
     * connect's request stated one: the account's word, and the same
     * on every call of the scope. Absent over a connect that stated
     * none, on a frontend request and on an API request. With
     * `identity` it is what a tool names that agent by to message it:
     * see `daemon.endpoints.agents.message`.
     */
    agent: ConnectedAgent.optional(),
  }),
  /**
   * A tool container of the daemon's, calling over its own daemon
   * connection by a connect, a frontend request or an API request: the
   * tool as the daemon attests one — its image, its template and
   * whose it is; a tool another daemon runs never calls here, so its
   * owner is never that — and the scope's id, as a client's is:
   * `{"kind":"tool","tool":{"kind":"tool",…},"scope":…}`.
   */
  z.object({ kind: z.literal("tool"), tool: Tool, scope: z.string() }),
  /**
   * The public, calling by an HTTP request to a URL the tool is
   * exposed at: the request it came on, as a scope, a random UUID the
   * daemon minted for that one request.
   */
  z.object({ kind: z.literal("public"), scope: z.string() }),
]);
export type Caller = z.infer<typeof Caller>;
