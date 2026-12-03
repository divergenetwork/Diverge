// Performing a container FUSE serve, rather than describing it:
// `execute` opens the scope naming the container and the subtree,
// waits for the provider to say it is serving, and hands back an
// `ExecuteHandle`. Its own files are flattened into it.

export * from "./error.js";
export * from "./execute.js";
export * from "./execute_handle.js";
