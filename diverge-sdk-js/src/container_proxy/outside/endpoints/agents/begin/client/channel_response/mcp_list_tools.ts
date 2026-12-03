// What a client's response frame carries on an `mcp_list_tools` channel: the
// caller's MCP servers' answer, relayed into the container —
// `shared.mcp.list_tools.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/list_tools/response/frame.js";
