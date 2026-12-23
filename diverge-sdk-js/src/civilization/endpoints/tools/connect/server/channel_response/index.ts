// What the civilization answers on each channel the client opened, one
// module per channel.
//
// The five `mcp_*` are what the tool's server answered: the
// exchange's own frame, `shared.mcp`'s, re-exported here since the
// path says this scope's answers live here, and they do. A `hold` is
// answered once, that the tool is held or why it is not, and its
// finish is the hold's end. The disconnect is answered by nothing:
// the scope's finish is its answer.

export * as hold from "./hold/index.js";
export * as mcp_call_tool from "./mcp_call_tool.js";
export * as mcp_list_resources from "./mcp_list_resources.js";
export * as mcp_list_tools from "./mcp_list_tools.js";
export * as mcp_notifications from "./mcp_notifications.js";
export * as mcp_read_resource from "./mcp_read_resource.js";
