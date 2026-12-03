// The caller's MCP servers, as one server the container calls.

import type * as call_tool from "../../shared/mcp/call_tool/index.js";
import type * as list_resources from "../../shared/mcp/list_resources/index.js";
import type * as list_tools from "../../shared/mcp/list_tools/index.js";
import type * as notifications from "../../shared/mcp/notifications/index.js";
import type * as read_resource from "../../shared/mcp/read_resource/index.js";

/**
 * The five MCP exchanges a container makes outward, answered by the
 * caller — the agent's tool calls go to servers that live with the
 * caller, and this is how they are reached.
 *
 * One logical server: however many the caller aggregates behind it,
 * the container sees one tool list and one resource list. Four
 * exchanges are answered once, each with its response frame — the
 * `result`, or the server's `error`; notifications is a stream the
 * caller pushes for as long as the container listens, whose `error`
 * is the last thing it says. An `error` is an MCP error relayed as
 * MCP says it — `-32601` is "no such tool", `-32602` "the arguments
 * were wrong" — and is not `shared.error.Error`.
 */
export interface McpServer {
  /** `tools/list`. */
  listTools(params: list_tools.request.Request): Promise<list_tools.response.Frame>;
  /** `resources/list`. */
  listResources(params: list_resources.request.Request): Promise<list_resources.response.Frame>;
  /** `tools/call`. */
  callTool(params: call_tool.request.Request): Promise<call_tool.response.Frame>;
  /** `resources/read`. */
  readResource(params: read_resource.request.Request): Promise<read_resource.response.Frame>;
  /** The notification stream, opened for one channel: everything the servers say on their own account, for as long as it lives. */
  notifications(): Promise<AsyncIterable<notifications.response.Frame>>;
}
