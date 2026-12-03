// What the proxy sends back on a FUSE serve, one module per kind of
// channel the server opens. Each ask's is the shared vocabulary's own
// answer — what the file or the directory holds, what an entry is,
// whether a change took — answered from the container's filesystem.
// `filetree` is the one stream: the subtree, then every change in it.

export * as filetree from "./filetree.js";
export * as list from "./list.js";
export * as mkdir from "./mkdir.js";
export * as read from "./read.js";
export * as remove from "./remove.js";
export * as rename from "./rename.js";
export * as setattr from "./setattr.js";
export * as stat from "./stat.js";
export * as truncate from "./truncate.js";
export * as write from "./write.js";
