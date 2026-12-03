// What the server sends back on a mount, one module per kind of ask
// the proxy opens. Each is the caller's answer, relayed: what the file
// or directory holds, what an entry is, whether a change took — the
// shape `shared.containers.fuse` defines.

export * as list from "./list.js";
export * as mkdir from "./mkdir.js";
export * as read from "./read.js";
export * as remove from "./remove.js";
export * as rename from "./rename.js";
export * as setattr from "./setattr.js";
export * as stat from "./stat.js";
export * as truncate from "./truncate.js";
export * as write from "./write.js";
