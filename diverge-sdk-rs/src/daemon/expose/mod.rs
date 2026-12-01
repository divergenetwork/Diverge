//! Exposing a tool's frontend or API to the public.
//!
//! A tool's template, a standalone tool's own record and a dependency
//! template each name what of the tool is to be reached at a public
//! URL, as a list of [`Expose`]: one door of the tool's program, and
//! optionally the provider that serves the URL and the last part of
//! the URL. The daemon keeps each one open on a provider that offers
//! [`expose`](crate::provider::endpoints::expose), and answers every
//! request the provider forwards by sending it to the tool's door, as
//! it sends a frontend request or an API request of its own clients.
//! What each came to is an [`Exposure`], which a get and a list of the
//! tool answer. The rules:
//!
//! 1. **An exposure lasts as long as its tool is there to expose**,
//!    its container running or not: a standalone tool's while its
//!    record exists; a dependency tool's while some agent's latest
//!    registration declares it.
//! 2. **The provider** is the one the entry names; else the tool's
//!    own, where it has one that offers `expose`; else the oldest
//!    provider on the daemon's record that is connected and offers
//!    it. Where none does, the exposure is not open.
//! 3. **The path** is the one the entry names; else thirty-two
//!    lowercase hexadecimal characters, the beginning of a hash of
//!    the door and of what names the tool once and for all — its
//!    template and its index, or, of a dependency tool, its template
//!    and its owner. The same tool has the same path at every start.
//! 4. **A request wakes the tool.** A request to an exposure is a
//!    frontend request or an API request: a tool that is down is
//!    started for it, and held up for as long as the request lasts.
//! 5. **The caller is the public.** Every such request reaches the
//!    tool's program with the caller
//!    [`Public`](crate::shared::mcp::attestation::Caller::Public),
//!    and no other. What the public may do is the program's to
//!    decide: the daemon judges no grant for it.
//! 6. **An exposure that is not open fails nothing.** A path another
//!    exposure of the daemon's holds on that provider, a provider that
//!    does not offer `expose`, or none connected, leaves that one
//!    exposure closed, its reason in its [`Exposure`]. The tool is
//!    made, and runs, all the same.
//! 7. **No two alike in one list.** Two entries of one list that name
//!    the same provider, or both none, are alike where they name the
//!    same path, and where they name no path and the same door. A
//!    list with two alike is the error of whatever names it.

mod door;
mod expose;
mod exposure;

pub use door::*;
pub use expose::*;
pub use exposure::*;
