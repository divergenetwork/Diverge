//! The provider's side of every handshake.
//!
//! [`ProviderAuthenticator`] holds the provider's side, and a
//! [`Judging`] of it is what one handshake asks: the provider's own
//! token, and whether a peer's token is one the provider serves on
//! that connection. The rules:
//!
//! 1. **Presenting.** The provider presents the token of its one
//!    `identity`, whatever issuer the peer's is from — see
//!    [`Own`](diverge_sdk::identities::Own).
//! 2. **Verifying.** There is no list of issuers. A peer's token is
//!    read for whom it claims to be, unsigned; one claiming an identity
//!    rule 3 does not admit is refused with nothing fetched; and only
//!    then is the token verified, against its own issuer's keys.
//! 3. **Admitting.** A peer that dialled the provider is admitted
//!    exactly when its `(issuer, subject)` is in `incoming`, or its
//!    issuer is one the provider admits every subject of — none, for
//!    a provider run from its configuration, which names identities
//!    and no issuer; see
//!    [`admitting_issuers`](ProviderAuthenticator::admitting_issuers).
//!    A peer
//!    the provider dialled, exactly when it is the identity that
//!    `outgoing` entry names. Neither list has a say over the other's
//!    connections.
//! 4. **Holding.** A connection whose handshake is done holds its
//!    peer's identity, [`Peers`], through
//!    [`hold`](ProviderAuthenticator::hold): one connection holds an
//!    identity at a time. A connection already holding it is replaced:
//!    it is told so, and ends, and the newer one is served. A peer
//!    whose connection vanished without a close, which this end cannot
//!    tell from one that is quiet, is so served again on its next
//!    handshake. Only a whole handshake holds, so a token without the
//!    key it names replaces nothing. The connection's end gives the
//!    identity back, through [`release`](ProviderAuthenticator::release),
//!    unless a newer connection holds it by then. The provider's own
//!    identity is never held.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod authenticator;
mod peers;

pub use authenticator::*;
pub use peers::*;
