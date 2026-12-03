// A daemons list's answers, read.

import * as base from "../../../../execute.js";
import type * as response from "../../server/response/index.js";

/** What ends a daemons list's stream other than its finish, past the machinery's own: the two refusals. */
export type Kinds = "already_open" | "unsupported";

/**
 * The listing as it is told: each response frame, to the finish.
 * `already_open` and `unsupported` end it as its error; everything
 * else is an item.
 */
export type ExecuteStream = base.ExecuteStream<response.Frame, Kinds>;

/** Why the listing ended other than by its finish. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The two refusals, as the stream's errors. */
export function terminal(frame: response.Frame): { readonly kind: Kinds } | undefined {
  return frame === "already_open" || frame === "unsupported" ? { kind: frame } : undefined;
}
