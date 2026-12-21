//! Who listens.

use diverge_sdk::shared::Identity;

use crate::judge::{Container, Who};
use crate::store::{AccountId, AgentId, ToolId};

/// A party that may listen for requests, as the daemon tells one from
/// another: what a request is made of, and what its creator is told
/// of once. It is the caller, whatever connection it is on, and
/// however many listens it has open: each of those is a [`Listen`].
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Party {
    /// An account, by its row.
    Account(AccountId),
    /// An administrator the configuration names, which has no row.
    Admin(Identity),
    /// An agent, by its row.
    Agent(AgentId),
    /// A tool, by its row.
    Tool(ToolId),
}

/// One listen a party has open: the party, and the number the hub
/// drew for it, which no other listen has while the daemon runs. A
/// party has as many as it opens, on one connection or on several;
/// each is sent what is made of the party, answers for itself, and
/// ends by itself. See [`Requests`](super::Requests), rule 8.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Listen {
    /// Whose it is.
    pub party: Party,
    /// Which of the party's it is.
    pub id: u64,
}

impl Party {
    /// The party a caller is.
    pub fn of(who: &Who) -> Party {
        match who {
            Who::Account(id, _) => Party::Account(*id),
            Who::Admin(identity, _) => Party::Admin(identity.clone()),
            Who::Container(declared) => match declared.container {
                Container::Agent(id) => Party::Agent(id),
                Container::Tool(id) => Party::Tool(id),
            },
        }
    }
}
