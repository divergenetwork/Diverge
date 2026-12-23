// Events: the graph of who sent to whom through the civilization.
//
// An EVENT is one edge of that graph: a sender and a receiver, each a
// `Party` — an account over an endpoint, an agent or a tool — named
// by what never changes and never by its name; a tool another civilization
// runs, which an agent lists, is a party as a tool of this civilization's
// is, its owner that civilization. One event per sender and
// receiver, with a `count` that grows; an edge is removed when either
// of its parties is deleted, and at no other time. What passed is not
// said: the receiver's kind implies it, a message for an agent, a
// call or a read for a tool, and for an account a message a tool of
// this civilization's sent over a connect the account holds to it, for the
// agent the connect is for. `list` is the one request.

export * from "./event.js";
export * from "./party.js";
export * as list from "./list/index.js";
