// Performing a read, rather than describing it.
//
// `execute` opens the scope naming the file and hands back an
// `ExecuteStream` of its bytes, piece by piece, to the finish — or the
// proxy's error, last. A read ends by itself, so there is no handle.

export * from "./error.js";
export * from "./execute.js";
export * from "./execute_stream.js";
