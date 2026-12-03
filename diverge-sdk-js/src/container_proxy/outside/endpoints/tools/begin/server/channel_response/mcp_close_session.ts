// What a server's response frame carries on an `mcp_close_session` channel: the
// container's own MCP server's answer, or the proxy's for a close —
// `shared.mcp.close_session.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/close_session/response/frame.js";
