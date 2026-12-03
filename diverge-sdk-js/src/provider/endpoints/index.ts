// What a client can ask a provider for.
//
// Each of these is one or more SCOPES — a request that opens one,
// whatever channels either side needs inside it, and the answer that
// comes back on channel `0`. Every request names itself with one byte
// at the front of its payload; the whole allocation is the table of
// `ClientRequest` (`client_request.ts`), the only place the values
// meet:
//
// | tag | request |
// |-----|---------|
// | `0`–`2` | `containers`: the agents' run, the tools' run, the FUSE serve |
// | `3`–`13` | `volumes`: list, stat, read, write, filetree, fuse_serve, create_capacity, create, edit_capacity, edit, delete |
// | `14`–`21` | `images`: list, stat, build, push, merge, publish, delete, read |
// | `22` | `info` |
// | `23` | `capacity` |
// | `24`–`29` | `daemons`: accept, connect, list, listen, message, announce |
// | `30`–`31` | `expose`: url, run |
//
// Seven scopes are held at most one of each per connection —
// `volumes.list`, `images.list`, `daemons.list`, `daemons.accept`,
// `daemons.listen`, `daemons.message` and `daemons.announce` — and a
// second opened while the first is open is answered `already_open`
// and finished, with nothing else done for it.

export * from "./client_request.js";

export * as capacity from "./capacity/index.js";
export * as containers from "./containers/index.js";
export * as daemons from "./daemons/index.js";
export * as expose from "./expose/index.js";
export * as images from "./images/index.js";
export * as info from "./info/index.js";
export * as volumes from "./volumes/index.js";
