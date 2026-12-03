// What a client's response frame carries on an `mcp_notifications` channel: the
// caller's MCP servers' answer, relayed into the container —
// `shared.mcp.notifications.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/notifications/response/frame.js";
