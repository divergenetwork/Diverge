// One thing a client sent that starts something.

import type { ScopeHandle } from "./scope_handle.js";

/**
 * What a `Session` yields: a token, or a request beside the scope that
 * answers it. Two kinds because a client initiates exactly two things:
 * an auth frame establishes the connection and a request opens a scope
 * on it — everything else a client sends lives inside a scope that
 * already exists, and the session routes it there without yielding
 * anything.
 *
 * A token here is a violation: the session is built once the handshake
 * is done, so one that arrives after it breaks the rule that each end
 * sends exactly one. The session reports it, in the order it came; the
 * holder ends the connection.
 *
 * A request's payload is the tag byte and the request's own bytes. It
 * rides beside the handle rather than inside it because it is read
 * exactly once, by whatever dispatches on it.
 */
export type Received = { readonly kind: "auth"; readonly payload: Uint8Array } | { readonly kind: "request"; readonly payload: Uint8Array; readonly handle: ScopeHandle };
