// Performing a connect: the exchange, rather than the description
// of it.
//
// `execute` opens the scope and reads the one answer; what it hands
// back is an `ExecuteHandle`, the scope held, with every channel a
// client may open on it as a method. It answers what the civilization asks
// on the connect as a caller that serves no message does.
// `executeAttended` hands those asks back instead, as `Asks`: what a
// civilization that holds the connect for an agent serves.
//
// Its own files are flattened into it.

export { Answers, Asks, type Ask } from "./asks.js";
export * from "./execute.js";
export * from "./execute_handle.js";
export { Hold, HoldError, type HoldErrorKind } from "./hold.js";
