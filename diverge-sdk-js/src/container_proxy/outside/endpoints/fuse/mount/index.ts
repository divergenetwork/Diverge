// Making one FUSE mount, and serving it.
//
// Split by who SENDS: `client` is the server's traffic, `server` the
// proxy's.
//
// The scope a mount opens is the MOUNT's life, which is the proxy's:
// nothing unmounts one. The server names a path and a kind; the proxy
// makes the mount and answers `ok` on channel `0` once it is made, and
// then nothing more there for as long as the proxy lives — or an
// error, and the finish. Every ask the mount makes from then on — a
// stat, a read, a write, a listing, a removal, a rename, a mkdir, a
// truncate, a setattr — is a channel the proxy opens on this scope.
// Which is why no ask names the mount: the scope is the mount, and the
// id the caller gave it stays with the server, which knows this scope
// by it.
//
// Channels go one way here. The proxy opens them; the server answers
// them. The server has nothing to ask a mount, and opens no channel on
// this scope.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
