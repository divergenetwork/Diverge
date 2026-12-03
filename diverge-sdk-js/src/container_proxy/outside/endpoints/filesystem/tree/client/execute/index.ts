// Performing a tree, rather than describing it.
//
// `execute` opens the scope naming what to leave out and hands back an
// `ExecuteStream` of the tree — a snapshot, then every change, for as
// long as the scope lives — and an `ExecuteHandle` whose one method
// sends the channel request that cancels it.

export * from "./error.js";
export * from "./execute.js";
export * from "./execute_handle.js";
export * from "./execute_stream.js";
