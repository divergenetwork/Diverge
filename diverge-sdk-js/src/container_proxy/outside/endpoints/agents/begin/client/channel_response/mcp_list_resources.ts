// What a client's response frame carries on an `mcp_list_resources` channel: the
// caller's MCP servers' answer, relayed into the container —
// `shared.mcp.list_resources.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/list_resources/response/frame.js";
