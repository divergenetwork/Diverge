// What only a Node host has, as `@diverge/sdk/node`: everything here
// reaches the filesystem, processes, the operating system's file
// locks or a listening socket, and so cannot be in the main entry,
// which a browser page loads.
//
// The rules:
//
// 1. **The main entry imports none of this.** Nothing `src/index.ts`
//    reaches imports a `node:` module, `koffi` or `ws`; every module
//    that does is reached from here alone.
// 2. **The same tree.** Each module keeps its place in the Rust
//    crate's tree (`identities`, `file_lock`, ...) and is exported
//    here under that name.
// 3. **The same turns.** A file lock here is the operating system's
//    own — `flock` on Unix, `LockFileEx` on Windows, through `koffi` —
//    so a Node program and a Rust one take turns at the same files.

// -- host modules: file_lock, process, postgres_supervisor, identities, identity_diverge_network --
export * as file_lock from "./file_lock/index.js";
export * as process from "./process.js";
export * as postgres_supervisor from "./postgres_supervisor/index.js";
export * as identities from "./identities/index.js";
export * as identity_diverge_network from "./identity_diverge_network/index.js";

// -- the wire's server half, where it listens --
export * as listen from "./wire/server/listen.js";
