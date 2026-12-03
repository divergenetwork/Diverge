// What a client's response frame carries on an `mcp_call_tool` channel: the
// caller's MCP servers' answer, relayed into the container —
// `shared.mcp.call_tool.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/call_tool/response/frame.js";
