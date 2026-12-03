// Info: asking a provider what it is — its version, and what it does.
//
// One question, one answer: a client asks, a provider says what it
// is, and the scope finishes. Split by who SENDS: the question is in
// `client`, the answer in `server`.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
