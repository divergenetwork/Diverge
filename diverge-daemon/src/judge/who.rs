//! Who a connection is served for.

use diverge_sdk::shared::Identity;
use diverge_sdk::shared::via::Via;

use super::Declared;
use crate::store::AccountId;

/// Who is asking, fixed at the handshake: an account, by its id and
/// nothing else — not its identity and not its grants, since both may
/// change while the connection lives, a rename, a role edited, and
/// every request reads them fresh as a [`Standing`](super::Standing);
/// or a container — an agent's or a tool's — by what its program declared at its registration, which nothing
/// changes for the run, and which container it is, whose attachments
/// attaching and detaching change and every request reads fresh; or
/// an administrator, by its identity, which the configuration fixes
/// for the daemon's life. A client's — an account's or an
/// administrator's — carries the `via` of the request it is asking,
/// set for each request as it is served — see [`asking`](Self::asking)
/// — and empty at the handshake: whom the client asks for, which is
/// part of who asks and changes no judgment.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Who {
    /// A client's account, and the `via` of the request.
    Account(AccountId, Via),
    /// A container, an agent's or a tool's, under the grants its
    /// program declared.
    Container(Declared),
    /// An administrator the configuration's `admins` names, by its
    /// identity: no account, and every grant there is; and the `via` of
    /// the request.
    Admin(Identity, Via),
}

impl Who {
    /// The account, when this is one.
    pub fn account(&self) -> Option<AccountId> {
        match self {
            Who::Account(id, _) => Some(*id),
            Who::Container(_) | Who::Admin(..) => None,
        }
    }

    /// Who asks one request: a client, asking for whom the request's
    /// `via` states; a container as it is, since a container's request
    /// adds nothing — see [`Via`].
    pub fn asking(self, via: Via) -> Who {
        match self {
            Who::Account(id, _) => Who::Account(id, via),
            Who::Admin(identity, _) => Who::Admin(identity, via),
            Who::Container(declared) => Who::Container(declared),
        }
    }
}
