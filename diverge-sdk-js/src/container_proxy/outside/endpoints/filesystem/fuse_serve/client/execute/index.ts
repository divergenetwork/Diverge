// Performing a FUSE serve, rather than describing it.
//
// `execute` opens the scope naming the subtree, waits for the proxy to
// say it is serving, and hands back an `ExecuteHandle`: one `ask` at a
// time, each its own channel and its own one answer — or one `relay`ed
// as it arrived from somewhere else — the `filetree`, and `cancel` to
// end the scope.

export * from "./error.js";
export * from "./execute.js";
export * from "./execute_handle.js";
