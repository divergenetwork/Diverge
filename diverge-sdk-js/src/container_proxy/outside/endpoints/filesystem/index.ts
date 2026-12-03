// The container's filesystem, from the server's side: watched, read,
// written, served.
//
// Four scopes, each the last hop of a channel the caller opens on the
// provider: `tree` is the container's tree as a stream, `read` one
// file's bytes, `write` one file put in place, and `fuse_serve` a
// subtree answered live, ask by ask, as a volume FUSE serve answers a
// mount. Their shapes are `shared.containers`'s and
// `shared.filetree`'s where they exist there; what is this wire's own
// is what the server names to open each.

export * as read from "./read/index.js";
export * as fuse_serve from "./fuse_serve/index.js";
export * as tree from "./tree/index.js";
export * as write from "./write/index.js";
