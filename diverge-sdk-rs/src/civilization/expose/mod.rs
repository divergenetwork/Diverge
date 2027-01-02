//! Exposing a tool's frontend or API to the public.
//!
//! A tool template names what of a tool made from it is to be
//! reached at a public
//! URL, as a list of [`Expose`]: one door of the tool's program, and
//! optionally the last part of the URL. The civilization itself serves
//! each one, on the port it serves this protocol on, by sending every
//! request to it to the tool's door, as
//! it sends a frontend request or an API request of its own clients.
//! What each is reached at is an [`Exposure`], which a get and a list of the
//! tool answer. The rules:
//!
//! 1. **An exposure is answered for as long as something has its tool**: an
//!    agent, by its template or attached, or an account or a template that names it
//!    its authorizer; the tool's container running or not. It is never
//!    opened and never closed: nothing about it keeps a tool from being
//!    attached or started.
//! 2. **The URL** is the address the public reaches the civilization
//!    at, a `/`, and the exposure's path. The address is the
//!    civilization's own setting, and is its host's word for how its port is
//!    reached: nothing tests it. A request to that URL, or to any URL
//!    beneath it, is a request to the exposure. The protocol is spoken at
//!    exactly `/`, which is no exposure's.
//! 3. **The path** is the one the entry names; else thirty-two
//!    lowercase hexadecimal characters, the beginning of a hash of
//!    the door and of what names the tool once and for all — its
//!    template and its owner, an owning agent by its template and its
//!    index. The same tool has the same path at every start. Only a
//!    tool that is nobody's in particular — its image's scope is
//!    `template` — may have a path named: one that is each agent's own
//!    would be many at one address, and no agent is given a tool of an
//!    `instance` image whose template names one. Its template is made
//!    all the same, as the scope is the image's to state.
//! 4. **A request wakes the tool.** A request to an exposure is a
//!    frontend request or an API request: a tool that is down is
//!    started for it, and held up for as long as the request lasts.
//! 5. **The caller is the public.** Every such request reaches the tool's
//!    program with the caller
//!    [`Public`](crate::shared::mcp::attestation::Caller::Public), and no
//!    other: every header named [`diverge.network`](crate::shared::mcp::KEY),
//!    in any letter case, is removed from it first. What the public may do
//!    is the program's to decide: no authorizer is asked about it.
//! 6. **The request is carried whole.** What follows the exposure's path,
//!    the query included, is the path the tool's program is asked for,
//!    beneath its door, and is `/` where nothing follows. Both bodies are
//!    carried as they come. A request that asks to switch protocols is
//!    carried past the switch, both ways, so a WebSocket is too.
//! 7. **No two alike in one list.** Two entries of one list are alike
//!    where they are at the same path: both name it, or both name
//!    none through the same door. A list with
//!    two alike is the error of whatever names it.
//! 8. **No two at one path, in all the civilization.** A path is one
//!    tool's, whether anything has the
//!    tool or not. A tool that would be at a path another has is not made,
//!    and what would have made it is refused, whole: an attach, an agent's
//!    create, or the naming of an authorizer. A tool has its paths
//!    from its making until its delete, so deleting it is what frees them.
//! 9. **A request not served.** A path that is no exposure's, or one
//!    whose tool nothing has, is answered `404`, and a tool that could not
//!    be started, or that gave no response, `502`: each a status with an
//!    empty body, and nothing of why. A response that breaks off after its
//!    head closes the connection, so that it is never taken for a whole
//!    one. A civilization that stops ends every request it is serving.
//! 10. **Only a door the image has.** An entry's door is one the
//!    document of the template's image states: its `frontend`, or its
//!    `api`. A tool whose template exposes a door its image does not
//!    state is not made, and what would have made it is refused, as in
//!    rule 8. Its template is made all the same, as
//!    the doors are the image's to state.

mod door;
mod expose;
mod exposure;

pub mod path;

pub use door::*;
pub use expose::*;
pub use exposure::*;
