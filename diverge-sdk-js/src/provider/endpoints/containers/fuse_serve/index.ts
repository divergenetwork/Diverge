// A container FUSE serve: a subtree of a running container served to
// the caller, whose FUSE asks it answers from the container's own
// filesystem, byte for byte as a volume FUSE serve answers them.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
