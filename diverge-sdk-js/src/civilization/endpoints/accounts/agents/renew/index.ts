// Renewing an agent an account holds.
//
// One request, one answer. A client names the agent, and the account
// where it is not the client's own; the civilization sets its lease to end
// seven days from now and answers when, or that the account holds no
// such agent, forbidden, or that it failed, and the scope finishes.
//
// Split by who SENDS, as everywhere else. A client asks — so the
// question is in `client` — and the civilization answers, so the answer is
// in `server`.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
