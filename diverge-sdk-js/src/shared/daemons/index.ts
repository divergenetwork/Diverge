// What a daemon connecting to another daemon through a provider is
// made of, which neither end's wire owns.
//
// The accepting daemon holds a `daemons::accept` scope on the
// provider; the connecting one opens a `daemons::connect` scope naming
// the acceptor by the identity the provider knows it by. The provider
// tells the acceptor of the connector as a `Connection`. From then on
// the messages of the connection cross the provider as bytes it does
// not read — the connector's one way, `client.Owned`, the acceptor's
// the other, `server.Owned` — beginning with the handshake's three
// frames in the clear, every one after sealed under keys only the two
// daemons hold.

export * from "./connection.js";
export * as client from "./client.js";
export * as server from "./server.js";
