// The FUSE vocabulary: what a mount asks of whoever serves it, and
// what it is answered.
//
// Nine asks, each one exchange on a channel of its own: `stat`,
// `read` and `list` look, each with an answer of its own; `write`,
// `truncate`, `setattr`, `remove`, `rename` and `mkdir` change
// something, and are each answered with an `ack`. Every frame is
// bytes, never JSON: a leading byte says which variant, and what
// follows is fixed-width integers, big-endian, and paths as UTF-8.
// The asks themselves are the container proxy's, under
// `container_proxy.outside.endpoints.fuse.mount`.

export * from "./error.js";
export * as bytes from "./bytes.js";
export * as prefixed from "./prefixed.js";
export * as time from "./time.js";
export * as entry from "./entry.js";
export * as ack from "./ack/index.js";
export * as stat from "./stat/index.js";
export * as read from "./read/index.js";
export * as list from "./list/index.js";
export * as setattr from "./setattr/index.js";
export * as mkdir from "./mkdir/index.js";
export * as remove from "./remove/index.js";
export * as rename from "./rename/index.js";
export * as truncate from "./truncate/index.js";
export * as write from "./write/index.js";

// Flattened into this module, as the Rust's `pub use`s are: each is
// also reachable through the module that holds it, with its codec.
export { Entry, Kind } from "./entry.js";
export { Listed } from "./listed.js";
export { Target } from "./target.js";
export { Time } from "./time.js";
export { Attrs } from "./setattr/attrs.js";
