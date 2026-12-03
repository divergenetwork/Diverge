// What the stamp writes: the caller, or the tool.

import type { Caller } from "./caller.js";
import type { Tool } from "./tool.js";

/**
 * What `attest` writes under the key: the `Caller` on a request, the
 * `Tool` on an answer — one or the other, never a choice, since which
 * side a `_meta` is on says which. Each writes its `kind`; an `Agent`
 * alone would not, and is written as the caller it is.
 */
export type Attested = Caller | Tool;
