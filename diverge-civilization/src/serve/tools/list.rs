//! Listing tools, and keeping the list.

use std::collections::HashMap;
use std::future::Future;

use diverge_sdk::civilization::endpoints::tools::list::client::request::{self, Filter};
use diverge_sdk::civilization::endpoints::tools::list::server::response::{Attached, Frame, Listed};
use diverge_sdk::civilization::grant::tools::Over;
use diverge_sdk::civilization::key;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Loaded, run_of};
use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who, filter};
use crate::serve::stream::{self, Source};
use crate::serve::reply;
use crate::store::{self, ToolId, agents, tools};

/// Send the list and its changes, then finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// One `Forbidden` with no `list` grant at all; else every tool any
/// `list` grant reaches that the request's filter lets through, oldest
/// first, the first `count` of them, one frame each, then the word
/// that the list is whole — and from then on each tool added, changed
/// or removed as registrations and edits make tools and change which
/// agents have them, as tools are tagged and removed, and as their
/// containers start and stop, until the client cancels. The agents and who has which tool are one load each for the whole
/// list, at every reading; a tool whose owning agent is gone is left
/// out.
/// Where the request's `arguments` is `true` each tool listed carries
/// its template's arguments: whoever may see the tool may see them,
/// and no further grant is asked for.
async fn serve(scope: &ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) -> Result<(), store::Error> {
    let standing = {
        let mut conn = civilization.store.acquire().await?;
        Standing::of(&mut conn, who).await?
    };
    let Some(standing) = standing else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    if !judge::tools::holds(&standing, Over::List) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let source = Tools {
        civilization,
        standing: &standing,
        filter: &frame.filter,
        arguments: frame.arguments,
    };
    stream::listing(scope, civilization, &[Kind::Tools], frame.count, &source, Frame::from)
    .await
}

/// The tools as the caller may list them now.
struct Tools<'a> {
    civilization: &'a Civilization,
    standing: &'a Standing,
    filter: &'a Filter,
    /// Whether the request asked for the templates' arguments.
    arguments: bool,
}

impl Source for Tools<'_> {
    type Key = (String, key::Owner);
    type Item = Listed;
    type Error = store::Error;

    fn read(&self) -> impl Future<Output = Result<Vec<((String, key::Owner), Listed)>, store::Error>> + Send {
        async move {
            let (all, rows, attached) = {
                let mut conn = self.civilization.store.acquire().await?;
                let all = tools::all(&mut conn).await?;
                let rows: HashMap<_, _> = agents::all(&mut conn).await?.into_iter().map(|agent| (agent.id, agent)).collect();
                let mut attached: HashMap<ToolId, Vec<Attached>> = HashMap::new();
                for hold in tools::holds::all(&mut conn).await? {
                    if let Some(agent) = rows.get(&hold.agent) {
                        attached.entry(hold.tool).or_default().push(Attached {
                            agent: agent.key(),
                            declared: hold.declared,
                            listed: hold.listed,
                        });
                    }
                }
                (all, rows, attached)
            };
            let runs: HashMap<_, _> = self
                .civilization
                .live
                .tool_runs()
                .await
                .into_iter()
                .map(|run| (run.id, run_of(&run)))
                .collect();
            let busy = self.civilization.live.busy_tools().await;
            let exposures = self.civilization.exposures.all_shown().await;
            let mut listed = Vec::new();
            for tool in &all {
                let Some(owner) = tool.owner(tool.owner_agent.and_then(|id| rows.get(&id))) else {
                    continue;
                };
                let loaded = Loaded {
                    owner,
                    attached: attached.get(&tool.id).cloned().unwrap_or_default(),
                    run: runs.get(&tool.id).cloned(),
                    active: busy.contains(&tool.id),
                };
                let facts = loaded.facts(tool);
                if !judge::tools::over(self.standing, Over::List, &facts) || !filter::tools::test(self.filter, &facts) {
                    continue;
                }
                let key = (tool.template.clone(), loaded.owner.clone());
                let mut reported = loaded.report(tool, self.arguments);
                reported.exposures = exposures.get(&tool.id).cloned().unwrap_or_default();
                listed.push((key, reported));
            }
            Ok(listed)
        }
    }
}
