//! Listing agents, and keeping the list.

use std::future::Future;

use diverge_sdk::civilization::endpoints::agents::list::client::request::{self, Filter};
use std::collections::BTreeMap;

use diverge_sdk::civilization::endpoints::agents::list::server::response::{Deleted, External, Frame, Item};
use diverge_sdk::civilization::grant::agents::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Failure;
use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who, filter};
use crate::logs;
use crate::serve::stream::{self, Source};
use crate::serve::reply;
use crate::store::{agents, agents_external};

/// Send the list and its changes, then finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// One `Forbidden` with no `list` grant at all; else every agent any
/// `list` grant reaches that the request's filter lets through, oldest
/// created first, the first `count` of them, one frame each, then the
/// word that the list is whole — and from then on each agent added,
/// changed or removed as the records, the attachments and the runs
/// change, until the client cancels. The log's length is as of the
/// agent's last change of state, not of its last line: the log's own
/// growth is read on `agents logs`.
async fn serve(scope: &ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) -> Result<(), Failure> {
    let standing = {
        let mut conn = civilization.store.acquire().await?;
        Standing::of(&mut conn, who).await?
    };
    let Some(standing) = standing else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    if !judge::agents::holds(&standing, Over::List) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let source = Listed {
        civilization,
        standing: &standing,
        filter: &frame.filter,
    };
    stream::listing(scope, civilization, &[Kind::Agents, Kind::Tools, Kind::Tools], frame.count, &source, Frame::from)
    .await
}

/// The agents as the caller may list them now.
struct Listed<'a> {
    civilization: &'a Civilization,
    standing: &'a Standing,
    filter: &'a Filter,
}

impl Source for Listed<'_> {
    type Key = (String, u64);
    type Item = Item;
    type Error = Failure;

    /// Every agent, each with where it is held on other civilizations; then
    /// every agent deleted that is still held somewhere, as a
    /// [`Deleted`], judged by its template and its index alone.
    fn read(&self) -> impl Future<Output = Result<Vec<((String, u64), Item)>, Failure>> + Send {
        async move {
            let (all, records) = {
                let mut conn = self.civilization.store.acquire().await?;
                (agents::all(&mut conn).await?, agents_external::all(&mut conn).await?)
            };
            let mut external: BTreeMap<(String, u64), Vec<External>> = BTreeMap::new();
            for record in &records {
                external.entry((record.template.clone(), record.index)).or_default().push(record.report());
            }
            let states = self.civilization.live.agent_states().await;
            let mut listed = Vec::new();
            for agent in &all {
                let state = states.get(&agent.id).copied().unwrap_or_default();
                if !judge::agents::over(self.standing, Over::List, agent, state) || !filter::agents::test(self.filter, agent, state) {
                    continue;
                }
                let logs_index = logs::count(&self.civilization.logs, agent.id).await?;
                let key = (agent.template.clone(), agent.index);
                let held = external.remove(&key).unwrap_or_default();
                listed.push((key, Item::Agent(agent.report(state.active, state.deployed, logs_index, held))));
            }
            // What is left is of agents that are gone, or that this
            // caller may not list: only the gone are items.
            let present: std::collections::HashSet<(String, u64)> = all.iter().map(|agent| (agent.template.clone(), agent.index)).collect();
            for ((template, index), held) in external {
                if present.contains(&(template.clone(), index)) {
                    continue;
                }
                if !judge::agents::over_deleted(self.standing, Over::List, &template, index) || !judge::agents::deleted(self.filter, &template, index) {
                    continue;
                }
                listed.push(((template.clone(), index), Item::Deleted(Deleted { template, index, external: held })));
            }
            Ok(listed)
        }
    }
}
