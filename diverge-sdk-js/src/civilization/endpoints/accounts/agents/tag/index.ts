// Putting tags on an agent an account holds.
//
// One request, one answer. A tag the agent held already is held still,
// and is not a failure.
//
// Split by who SENDS, as everywhere else. A client asks — so the
// question is in `client` — and the civilization answers, so the answer is
// in `server`.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
