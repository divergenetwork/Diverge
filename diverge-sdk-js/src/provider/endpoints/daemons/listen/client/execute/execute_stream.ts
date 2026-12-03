// A listen's messages, read.

import * as base from "../../../../execute.js";
import * as response from "../../server/response/index.js";

/** What ends a listen's stream other than its finish, past the machinery's own: the two refusals. */
export type Kinds = "unsupported" | "already_open";

/**
 * The messages sent to the caller, each as it is taken, to the
 * finish. `unsupported` and `already_open` end it as its error.
 */
export type ExecuteStream = base.ExecuteStream<response.Message, Kinds>;

/** Why the listen ended other than by its finish. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** A response, read to its message, or to the refusal that ends the stream. */
function decode(bytes: Uint8Array): response.Message | Kinds {
  const frame = response.decode(bytes);
  return typeof frame === "string" ? frame : frame.message;
}

/** The stream over a listen's scope: a refusal ends it, so every item is a message. */
export function stream(scope: ConstructorParameters<typeof base.ExecuteStream>[0]): ExecuteStream {
  const read = new base.ExecuteStream<response.Message | Kinds, Kinds>(scope, decode, (item) =>
    typeof item === "string" ? { kind: item } : undefined,
  );
  return read as ExecuteStream;
}
