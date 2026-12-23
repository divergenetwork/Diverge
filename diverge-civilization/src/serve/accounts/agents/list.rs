//! Listing the agents accounts hold, and keeping the list.

use std::collections::HashMap;
use std::future::Future;

use diverge_sdk::civilization::endpoints::accounts::agents::list::client::request::{self, Filter};
use diverge_sdk::civilization::endpoints::accounts::agents::list::server::response::{Agent, Frame};
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::mcp::attestation::AccountAgent;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::serve::stream::{self, Source};
use crate::store::{self, accounts, accounts_agents};

/// Send the list and its changes, then finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// One `Forbidden` with no `agents_list` grant at all; else every
/// agent held by an account an `agents_list` grant reaches that the
/// request's filter lets through, oldest created first, the first
/// `count` of them, then the word that the list is whole — and from
/// then on each agent added, changed or removed as the records, their
/// tools and the accounts change, until the client cancels.
async fn serve(scope: &ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) -> Result<(), store::Error> {
    let standing = {
        let mut conn = civilization.store.acquire().await?;
        Standing::of(&mut conn, who).await?
    };
    let Some(standing) = standing else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    if !judge::accounts::holds(&standing, Over::AgentsList) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let source = Listed { civilization, standing: &standing, filter: &frame.filter };
    stream::listing(scope, civilization, &[Kind::AccountsAgents, Kind::Accounts, Kind::Roles], frame.count, &source, Frame::from).await
}

/// The agents as the caller may list them now.
struct Listed<'a> {
    civilization: &'a Civilization,
    standing: &'a Standing,
    filter: &'a Filter,
}

impl Source for Listed<'_> {
    type Key = (Identity, AccountAgent);
    type Item = Agent;
    type Error = store::Error;

    fn read(&self) -> impl Future<Output = Result<Vec<((Identity, AccountAgent), Agent)>, store::Error>> + Send {
        async move {
            let (held, rows, admin_tags) = {
                let mut conn = self.civilization.store.acquire().await?;
                (accounts_agents::all(&mut conn).await?, accounts::all(&mut conn).await?, store::admins::all(&mut conn).await?)
            };
            let rows: HashMap<Identity, accounts::Account> = rows.into_iter().map(|row| (row.identity.clone(), row)).collect();
            let connected = self.civilization.live.connected().await;
            let admins_connected = self.civilization.live.admins_connected().await;
            let mut listed = Vec::new();
            for one in held {
                // The holder judged as `holder` judges it: a stored
                // account, else an administrator, else nobody's.
                let reached = match rows.get(&one.holder) {
                    Some(row) => judge::accounts::over(self.standing, Over::AgentsList, row, connected.contains(&row.id)),
                    None if self.civilization.authenticator.is_admin(&one.holder) => {
                        let tags = admin_tags.get(&one.holder).cloned().unwrap_or_default();
                        judge::accounts::over_admin(self.standing, Over::AgentsList, &one.holder, &tags, admins_connected.contains(&one.holder))
                    }
                    None => false,
                };
                if !reached || !test(self.filter, &one) {
                    continue;
                }
                let open = accounts_agents::connected(self.civilization, &one).await;
                listed.push(((one.holder.clone(), one.agent.clone()), one.report(|tool| open.contains(&tool))));
            }
            Ok(listed)
        }
    }
}

/// Whether `held` passes `filter`.
fn test(filter: &Filter, held: &accounts_agents::Held) -> bool {
    let civilization = held.agent.civilization();
    (filter.identities.is_empty() || filter.identities.contains(&held.holder))
        && (filter.civilizations.is_empty() || filter.civilizations.contains(&civilization))
        && (filter.templates.is_empty() || filter.templates.contains(&held.agent.template))
        && (filter.tools.is_empty() || held.tools.iter().any(|(_, template)| filter.tools.contains(template)))
        && filter.all_tags.iter().all(|tag| held.tags.contains(tag))
        && (filter.any_tags.is_empty() || filter.any_tags.iter().any(|tag| held.tags.contains(tag)))
        && filter.created_from.is_none_or(|from| held.created >= from)
        && filter.created_to.is_none_or(|to| held.created <= to)
}
