// Performing a write, rather than describing it.
//
// `execute` opens the scope naming the file, answers the one channel
// the proxy opens with the content, piece by piece, and waits for the
// proxy to say the file landed. One call is the whole write.

export * from "./error.js";
export * from "./execute.js";
