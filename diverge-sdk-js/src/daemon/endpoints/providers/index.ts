// Providers: the records of the providers the daemon works with.
//
// A provider is a record, by the identity its token establishes in the
// handshake — the `(issuer, subject)` — with the `Direction` its
// connection is made in, and whether it is enabled. The daemon keeps
// a pool of connections to each provider, between the `min` and the
// `max` of its `connections` settings, and puts each thing it asks on
// one drawn at random, the likelier the more room it has: to a
// provider it dials it opens them
// itself, ahead of need, and closes those left unused; a provider
// that dials the daemon opens as many as it will, and the daemon uses
// every one. All of them are the one provider, which is connected
// while there is at least one. `add`, `edit`,
// `delete`, `enable`, `disable`, `tag` and `untag` change the records,
// each change taking effect at once; a delete forgets only a disabled
// provider nothing is pinned to. An edit closes a connection only
// when the record's `ips` no longer admit its source address, and
// takes down the runs on that connection alone. A
// provider carries nothing between daemons: it runs this daemon's
// containers, keeps its volumes and its images, and exposes its
// tools. Another daemon is not reached through one: see
// `daemon.endpoints.daemons`.
// A list or a get reports the daemon's `Status` with each and its latest
// capacity.

export * from "./direction.js";
export * from "./ip.js";
export * from "./status.js";
export * as add from "./add/index.js";
export * as delete from "./delete/index.js";
export * as disable from "./disable/index.js";
export * as edit from "./edit/index.js";
export * as enable from "./enable/index.js";
export * as get from "./get/index.js";
export * as list from "./list/index.js";
export * as tag from "./tag/index.js";
export * as untag from "./untag/index.js";
