//! Exposing one path, for as long as the scope is open.
//!
//! A connector opens the scope with a path and, optionally, a
//! container and one of its doors. The provider answers exactly one
//! response first: `Exposed`, and the scope stays open; or one
//! refusal, and the finish follows it. From the `Exposed` to the
//! scope's finish, every HTTP request the provider receives at the
//! exposure's URL, or beneath it, is forwarded: to the container's
//! door, where the request named a container; to the connector, on
//! this scope, where it named none.
//!
//! # The scope
//!
//! The rules:
//!
//! 1. **The path.** The request's `path` is one
//!    [`path::valid`](super::path::valid) states. A path that is not
//!    is refused `{"kind":"invalid"}`.
//! 2. **One exposure per path.** A request whose path the caller's
//!    identity already exposes, on this connection or on another, is
//!    refused `AlreadyExposed`. The paths of other identities are not
//!    consulted.
//! 3. **Any number at once.** One connection holds any number of
//!    these scopes open at once, each with its own path.
//! 4. **The container.** A container is named by the id its run
//!    answered, with one door, `frontend` or `api`. The connector must
//!    be running it: a container the connector is not running, and an
//!    id under which nothing runs, are refused alike,
//!    `{"kind":"missing"}`. A container that is an agent's is refused
//!    `{"kind":"invalid"}`: an agent has neither door. A container is
//!    running from the moment the provider first sends its id on its
//!    run's scope until that run ends: a request naming the id is not
//!    refused `missing` for following the id closely, and a request
//!    naming the id of a run that has ended is refused `missing`.
//! 5. **The exposure is the scope.** The exposure begins with
//!    `Exposed` and ends with the scope. The scope ends at the
//!    connector's [`Cancel`](client::channel_request::Frame::Cancel),
//!    at the end of the connector's connection, and, where the
//!    request named a container, at the end of that container's run.
//!    The provider sends the finish, and no response precedes it but
//!    the `Exposed`.
//! 6. **Dropped at the end.** At the scope's end the provider drops
//!    every request to the exposure that is in flight: it closes the
//!    caller's connection, an upgraded one included, and it stops the
//!    request at the container's door where one was open.
//! 7. **The header removed.** The provider removes every header named
//!    [`diverge.network`](crate::shared::mcp::KEY), in any
//!    letter case, from every request it forwards.
//!
//! # With a container
//!
//! The provider forwards each request to the named door itself, as a
//! [`frontend`](crate::shared::containers::frontend) request or an
//! [`api`](crate::shared::containers::api) request is forwarded: the
//! path it sends is the door's prefix, `/frontend` or `/api`, followed
//! by what follows the exposure's path in the URL, query included. No
//! frame of the request reaches the connector, and the provider opens
//! no channel on the scope.
//!
//! # Without a container
//!
//! Each HTTP request is a pair of channels on the scope, as a
//! container program's [daemon connection](crate::shared::containers::daemon)
//! is. The rules:
//!
//! 1. **The provider's half.** The provider opens one channel per
//!    request, carrying a
//!    [`server::channel_request::Frame`]: an id, and the request's
//!    head. The id is unique among the requests of the scope that are
//!    not over.
//! 2. **The head.** The head's `path` is what follows the exposure's
//!    path in the URL, query included; it begins with `/`, and is `/`
//!    alone where nothing follows. The method and the headers are the
//!    request's own, less the header rule 7 removes.
//! 3. **The answer.** The connector answers the provider's half with
//!    the response, as [`frontend::output`](crate::shared::containers::frontend::output)
//!    frames: exactly one `Head`, then zero or more `Body`; or one
//!    `Error` alone; and then it finishes the channel.
//! 4. **Declined.** A finish of the provider's half that no `Head`
//!    precedes is the request declined. What the provider answers the
//!    caller then is the provider's own.
//! 5. **The connector's half.** The connector opens at most one
//!    channel per request, a
//!    [`Request`](client::channel_request::Frame::Request) quoting the
//!    id. The provider answers it with the request's body, as
//!    [`frontend::input`](crate::shared::containers::frontend::input)
//!    frames: zero or more `Body`, then one `End`; and then it
//!    finishes the channel. It sends no `Cancel`. A request the
//!    connector opens no half for has its body read by nobody.
//! 6. **An id not open.** A `Request` quoting an id that names no
//!    request in flight, or one whose half is already open, is
//!    finished at once with no response.
//! 7. **An upgrade.** After a `Head` whose status is `101` the
//!    protocol is switched, as the frontend's rule 4 states it: each
//!    `Body` on the connector's half carries bytes the caller sends,
//!    and each `Body` on the provider's half carries bytes for the
//!    caller, until either side ends. The `End` on the connector's
//!    half follows the last of the caller's bytes.
//! 8. **The caller gone.** When the caller is gone before the
//!    response is whole, the provider finishes the connector's half
//!    with no `End`, and it goes on taking what the connector sends on
//!    the provider's half and discards it, until the connector
//!    finishes that channel or the scope ends. The provider sends the
//!    connector no cancel.
//! 9. **The scope's cancel alone.** No channel of the scope has a
//!    cancel of its own. The connector stops one request by finishing
//!    the provider's half, and every request by the scope's `Cancel`.
//!
//! Split by who SENDS: [`client`] is the connector's traffic,
//! [`server`] the provider's.

pub mod client;
pub mod server;
