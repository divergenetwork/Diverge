// Performing a mount, rather than describing it.
//
// `execute` opens the scope naming the path and the kind, waits for
// the proxy to say the mount is made, and hands back an
// `ExecuteHandle`, through which the server answers the mount's asks
// by the proxy's channel numbers, and the `Asks` the mount makes on
// its scope, each an `Ask` with no mount id — the scope is the mount,
// and the server knows which.

export * from "./ask.js";
export * from "./error.js";
export * from "./execute.js";
export * from "./execute_handle.js";
