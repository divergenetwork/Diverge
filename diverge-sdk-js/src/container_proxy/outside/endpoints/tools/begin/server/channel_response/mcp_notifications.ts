// What a server's response frame carries on an `mcp_notifications` channel: the
// container's own MCP server's answer, or the proxy's for a close —
// `shared.mcp.notifications.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/notifications/response/frame.js";
