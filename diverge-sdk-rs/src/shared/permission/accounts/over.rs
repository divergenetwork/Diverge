//! What is done to accounts that exist.

use serde::{Deserialize, Serialize};

/// The actions over accounts that exist, which a grant reaches as far
/// as its `within` says. Snake case on the wire: `"get"`, `"list"`,
/// `"delete"`, `"edit"`, `"logs"`, `"disconnect"`, `"request"`,
/// and the `"agents_…"` actions over the agents an account holds:
/// `"agents_list"`, `"agents_get"`, `"agents_create"`,
/// `"agents_renew"`, `"agents_delete"`, `"agents_tag"`,
/// `"agents_untag"`, `"agents_attach"`, `"agents_detach"`. An
/// `agents_…` action reaches an account as every other does, and
/// allows that action over the agents it holds. A role grant whose
/// `within` is `{"self":true}` reaches the account that holds it, and
/// no other: the agents an account holds of its own.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Over {
    /// Get one, as
    /// [`accounts::get`](crate::daemon::endpoints::accounts::get) does.
    Get,
    /// List them, as
    /// [`accounts::list`](crate::daemon::endpoints::accounts::list)
    /// does; the list sends what the grant reaches.
    List,
    /// Delete one, as
    /// [`accounts::delete`](crate::daemon::endpoints::accounts::delete)
    /// does.
    Delete,
    /// Change one, as
    /// [`accounts::edit`](crate::daemon::endpoints::accounts::edit)
    /// does.
    Edit,
    /// Read one's command log, as
    /// [`logs`](crate::daemon::endpoints::logs) does.
    Logs,
    /// Close every connection a client has as one, as
    /// [`accounts::disconnect`](crate::daemon::endpoints::accounts::disconnect)
    /// does.
    Disconnect,
    /// Make a request of them, as
    /// [`requests::create`](crate::daemon::endpoints::requests::create)
    /// does: a request is made of an account it addresses — by itself, by
    /// a tag, or as one of all — only where the grant reaches it.
    Request,
    /// List the agents one holds, as
    /// [`accounts agents list`](crate::daemon::endpoints::accounts::agents::list)
    /// does; the list sends the agents of the accounts the grant
    /// reaches.
    AgentsList,
    /// Get one agent one holds, as
    /// [`accounts agents get`](crate::daemon::endpoints::accounts::agents::get)
    /// does, over an agent the account holds.
    AgentsGet,
    /// Hold an agent for one, or renew one it holds, as
    /// [`accounts agents create`](crate::daemon::endpoints::accounts::agents::create)
    /// does, over an agent the account holds.
    AgentsCreate,
    /// Renew one agent one holds, as
    /// [`accounts agents renew`](crate::daemon::endpoints::accounts::agents::renew)
    /// does, over an agent the account holds.
    AgentsRenew,
    /// Delete one agent one holds, as
    /// [`accounts agents delete`](crate::daemon::endpoints::accounts::agents::delete)
    /// does, over an agent the account holds.
    AgentsDelete,
    /// Put tags on one agent one holds, as
    /// [`accounts agents tag`](crate::daemon::endpoints::accounts::agents::tag)
    /// does, over an agent the account holds.
    AgentsTag,
    /// Take tags off one agent one holds, as
    /// [`accounts agents untag`](crate::daemon::endpoints::accounts::agents::untag)
    /// does, over an agent the account holds.
    AgentsUntag,
    /// Attach a tool to one agent one holds, as
    /// [`accounts agents attach`](crate::daemon::endpoints::accounts::agents::attach)
    /// does, over an agent the account holds; the tool must also be
    /// one the grants allow connecting to.
    AgentsAttach,
    /// Detach a tool from one agent one holds, as
    /// [`accounts agents detach`](crate::daemon::endpoints::accounts::agents::detach)
    /// does, over an agent the account holds.
    AgentsDetach,
}
