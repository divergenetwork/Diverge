// Volumes: what a provider keeps for a caller on its disk. The eleven
// scopes, in the order a caller uses them — find one, examine it, read
// a file out of it, write one in, see its tree, serve its files live,
// ask how large one may be made, make one, ask how far one may grow,
// resize it, destroy it — the mode a volume is in, the rule every path
// answers to, and the refusals the handlers answer on their own.

export * from "./mode.js";

export * as create from "./create/index.js";
export * as create_capacity from "./create_capacity/index.js";
export * as delete from "./delete/index.js";
export * as edit from "./edit/index.js";
export * as edit_capacity from "./edit_capacity/index.js";
export * as filetree from "./filetree/index.js";
export * as list from "./list/index.js";
export * as read from "./read/index.js";
export * as fuse_serve from "./fuse_serve/index.js";
export * as stat from "./stat/index.js";
export * as write from "./write/index.js";

export * as names from "./names.js";
export * as refusal from "./refusal.js";
