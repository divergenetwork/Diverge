// Sending messages to the agent.
//
// The caller opens a channel with `request.Request`, a batch of
// messages for the agent, in order, and the provider answers once —
// with one `response.Frame` naming the batch's fate — whenever that
// fate is known. Then the finish. A run ending does not lose a batch:
// what it left waiting starts the next. Nothing withdraws a batch once
// sent. This is the one way into an agent; what the agent says rides
// the run scope's own main stream, and no channel carries it.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
