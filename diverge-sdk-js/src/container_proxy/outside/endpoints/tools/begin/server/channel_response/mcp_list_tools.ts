// What a server's response frame carries on an `mcp_list_tools` channel: the
// container's own MCP server's answer, or the proxy's for a close —
// `shared.mcp.list_tools.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/list_tools/response/frame.js";
