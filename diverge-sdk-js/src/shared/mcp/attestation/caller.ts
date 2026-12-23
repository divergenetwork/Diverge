// Who a request came from.

import { z } from "zod";
import { Identity } from "../../identity.js";
import { AccountAgent } from "./account_agent.js";
import { Agent } from "./agent.js";
import { Tool } from "./tool.js";

/**
 * Who a request came from, as the civilization attests it on the request's
 * `_meta`, and in the `diverge.network` header of every frontend
 * request and every API request. Tagged by `kind`, four kinds, one
 * for each kind of requester a civilization has:
 *
 * 1. An agent, by its image and its key: the same caller whichever
 *    way the agent comes — an MCP call its container sent, or a
 *    frontend request or an API request it put to the civilization over its
 *    own civilization connection. It carries no scope.
 * 2. A client — an account of the civilization's, or one of its
 *    administrators — reaching the tool over a connect, a frontend
 *    request or an API request: by the identity its handshake
 *    established — as every `Creator.client` names the same client —
 *    and the scope's id — and, over a connect, the agent the connect
 *    is for: one the account holds on that civilization with the tool
 *    attached, see `AccountAgent`. Nothing more: not that agent's
 *    image, and not its name.
 * 3. A tool container of the civilization's, reaching the tool over its own
 *    civilization connection by a frontend request or an API request: the
 *    tool as the civilization attests one, and the scope's id.
 * 4. The public: whoever sent an HTTP request to a public URL the
 *    tool is exposed at. Nothing is known of it but the id of the one
 *    request, and the civilization judged no grant for it: what the public
 *    may do is the tool's program's to decide. It comes by a frontend
 *    request or an API request only.
 *
 * Nothing a caller says of itself is trusted: every member is the
 * civilization's own word, set in place of whatever the caller sent. A
 * client's `agent` is a record the civilization holds for that account: the
 * civilization vouches that the account holds it, with the tool attached,
 * and for nothing the account said of it. A client's `scope` is
 * minted for the one connect, frontend or API scope the call came on,
 * and a tool's for the one frontend or API scope, so two scopes of
 * one caller are two callers to a tool, and two MCP sessions; an
 * agent has none, and one session with each tool, whichever way it
 * comes.
 */
export const Caller = z.discriminatedUnion("kind", [
  /** An agent of the civilization's. */
  z.object({ kind: z.literal("agent"), ...Agent.shape }),
  /**
   * A client of the civilization's, calling over a connect, a frontend
   * request or an API request: the account the connection is, and the
   * scope's id, a random UUID the civilization minted for that one scope:
   * `{"kind":"client","identity":{"issuer":…,"subject":…},"scope":…}`,
   * with
   * `"agent":{"civilization_issuer":…,"civilization_subject":…,"template":…,"index":…}`
   * beside them over a connect.
   */
  z.object({
    kind: z.literal("client"),
    identity: Identity,
    scope: z.string(),
    /**
     * The agent the connect is for: one the account holds, with the
     * tool attached, and the same on every call of the scope. Present
     * on every call over a connect, absent on a frontend request and
     * on an API request. With `identity` it is what a tool names that
     * agent by to message it: see `civilization.endpoints.agents.message`.
     */
    agent: AccountAgent.optional(),
  }),
  /**
   * A tool container of the civilization's, calling over its own civilization
   * connection by a frontend request or an API request: the
   * tool as the civilization attests one — its image, its template and
   * whose it is; a tool another civilization runs never calls here, so its
   * owner is never that — and the scope's id, as a client's is:
   * `{"kind":"tool","tool":{"kind":"tool",…},"scope":…}`.
   */
  z.object({ kind: z.literal("tool"), tool: Tool, scope: z.string() }),
  /**
   * The public, calling by an HTTP request to a URL the tool is
   * exposed at: the request it came on, as a scope, a random UUID the
   * civilization minted for that one request.
   */
  z.object({ kind: z.literal("public"), scope: z.string() }),
]);
export type Caller = z.infer<typeof Caller>;
