// What a server's response frame carries on an `mcp_read_resource` channel: the
// container's own MCP server's answer, or the proxy's for a close —
// `shared.mcp.read_resource.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/read_resource/response/frame.js";
