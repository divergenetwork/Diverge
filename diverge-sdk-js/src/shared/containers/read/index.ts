// Reading one file out of a container.
//
// One file, never a directory: nothing walking a filesystem from
// userspace can take a consistent snapshot of one, so a directory read
// would be N files read at N instants wearing one stream as a
// disguise. Reading them one at a time is the same thing, honestly
// labelled, and composes with the filetree, which says what exists and
// what changed while the reads were happening.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
