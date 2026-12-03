// What the proxy sends back on a tree: a `shared.filetree` stream —
// one snapshot carrying the whole tree, then one frame per change for
// as long as the server watches, every path from the container's root
// — or the error that ends it.

export * from "./frame.js";
