// Taking tags off an agent an account holds.
//
// One request, one answer. A tag the agent did not hold is not a
// failure.
//
// Split by who SENDS, as everywhere else. A client asks — so the
// question is in `client` — and the civilization answers, so the answer is
// in `server`.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
