// An announce, held.

import * as base from "../../../../execute.js";
import * as response from "../../server/response/index.js";

/** What ends an announce other than its finish, past the machinery's own: the two refusals. */
export type Kinds = "already_open" | "unsupported";

/**
 * An announce's scope, read: it yields nothing while the announce
 * stands, and ends at the finish — after the cancel, or with the
 * connection — or with a refusal as its error. Every response an
 * announce has is a refusal, so the stream has no items.
 */
export type ExecuteStream = base.ExecuteStream<never, Kinds>;

/** Why the announce ended other than by its finish. */
export const ExecuteStreamError = base.ExecuteStreamError;
export type ExecuteStreamError = base.ExecuteStreamError<Kinds>;

/** The stream over an announce's scope. */
export function stream(scope: ConstructorParameters<typeof base.ExecuteStream>[0]): ExecuteStream {
  const read = new base.ExecuteStream<response.Frame, Kinds>(scope, response.decode, (frame) => ({ kind: frame }));
  return read as unknown as ExecuteStream;
}
