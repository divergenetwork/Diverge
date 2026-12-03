// The frame-level client, held through an app's native side.
//
// The app's native side holds the authenticated connection and its
// own `Handle`; the page asks it, frame by frame, through four
// commands, and receives frames WHOLE on the app's channels, each
// channel ending with one empty message when the native side's
// receiver closes. Numbers are minted natively and handed back. Above
// the handle, nothing differs from the socket half: the same scope,
// the same receivers of the same frames, closed for the same reasons,
// and a send refused the same way. The webview never holds an address
// or a credential.
//
// Both sides are here. The page's: `handle`, over a `Transport`, and
// the link's two commands, `link.status` and `reset`. The native
// side's, for a host written in this language rather than the Rust:
// `Link`, the one connection and its `Redial`; `forward`, one
// receiver's frames to the page; and `Refusal` and `WireStatus`, what
// a command answers with. The Rust's modules are modules here —
// `forward`, `link`, `redial`, `refusal`, `status` — and their types
// are named flat beside them, as the Rust re-exports them.

export * from "./transport.js";
export * from "./commands.js";
export * from "./handle.js";
export * as forward from "./forward.js";
export * as link from "./link.js";
export * as redial from "./redial.js";
export * as refusal from "./refusal.js";
export * as status from "./status.js";
export { Link, reset } from "./link.js";
export { DEFAULT_PAUSE, Redial } from "./redial.js";
export { refusalOf } from "./refusal.js";
export { WireStatus } from "./status.js";
