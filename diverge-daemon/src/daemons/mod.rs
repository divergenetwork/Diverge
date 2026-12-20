//! The connections to other daemons, each dialled by this daemon for
//! one use.
//!
//! A remote daemon is a [record](crate::store::daemons): its ID, the
//! remote's identity, our account there, and the address it is dialled
//! at. [`dial`] is one connection to it, made now: the address
//! dialled, the [`handshake`](diverge_sdk::wire::handshake) made as
//! our account there, the remote admitted only as the daemon the
//! record names. No provider is asked, and none carries it. What a
//! connection is FOR is acting as this daemon on that one as that
//! account, and each such act has a connection of its own, a
//! [`Dialled`], which it holds for as long as it lasts: a relayed
//! request, put on it whole; a remote tool, whose `tools::connect` is
//! opened on it for the tool's MCP exchanges to travel on; an image
//! looked for there; a volume there, mounted. None is kept for the
//! next, and none is shared. The other direction — a daemon reaching
//! this one — is a socket this daemon accepts, as any account's is.
//! [`Fail`] is why no connection could be made.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod dial;
mod fail;

pub use dial::*;
pub use fail::*;
