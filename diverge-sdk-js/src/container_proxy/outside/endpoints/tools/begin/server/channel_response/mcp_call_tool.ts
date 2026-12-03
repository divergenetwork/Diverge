// What a server's response frame carries on an `mcp_call_tool` channel: the
// container's own MCP server's answer, or the proxy's for a close —
// `shared.mcp.call_tool.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/call_tool/response/frame.js";
