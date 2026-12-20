// Providers: the records of the providers the daemon works with.
//
// A provider is a record, by the identity its token establishes in the
// handshake — the `(issuer, subject)` — with the `Direction` its
// connection is made in, and whether it is enabled. `add`, `edit`,
// `delete`, `enable`, `disable`, `tag` and `untag` change the records,
// each change taking effect at once; a delete forgets only a disabled
// provider nothing is pinned to. An edit closes the connection only
// when the record's `ips` no longer admit its source address. A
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
