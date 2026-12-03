// What a serve answers on each channel a caller opens: the file tree,
// and the FUSE vocabulary's own answers, by the ask they answer —
// `write`, `truncate`, `setattr`, `remove`, `rename` and `mkdir` each
// an `ack`. The cancel has no answer.

export * as filetree from "./filetree/index.js";
export * as list from "./list/index.js";
export * as mkdir from "./mkdir/index.js";
export * as read from "./read/index.js";
export * as remove from "./remove/index.js";
export * as rename from "./rename/index.js";
export * as setattr from "./setattr/index.js";
export * as stat from "./stat/index.js";
export * as truncate from "./truncate/index.js";
export * as write from "./write/index.js";
