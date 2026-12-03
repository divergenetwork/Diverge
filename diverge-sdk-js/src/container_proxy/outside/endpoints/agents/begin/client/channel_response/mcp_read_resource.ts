// What a client's response frame carries on an `mcp_read_resource` channel: the
// caller's MCP servers' answer, relayed into the container —
// `shared.mcp.read_resource.response`'s, named here.

export { Frame, decode } from "../../../../../../../shared/mcp/read_resource/response/frame.js";
