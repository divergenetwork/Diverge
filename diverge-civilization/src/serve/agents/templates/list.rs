//! Listing agent templates, and keeping the list.

use std::future::Future;

use diverge_sdk::civilization::grant::agents_templates::Over;
use diverge_sdk::civilization::endpoints::agents::templates::list::client::request::{self, Filter};
use diverge_sdk::civilization::endpoints::agents::templates::list::server::response::{Frame, Listed};
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who, filter};
use crate::serve::stream::{self, Source};
use crate::serve::reply;
use crate::store::{self, agents_templates};
use super::in_use;

/// Send the list and its changes, then finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// One `Forbidden` with no `list` grant at all; else every template
/// any `list` grant reaches that the request's filter lets through,
/// oldest first, the first `count` of them, one frame each, then the
/// word that the list is whole — and from then on each template added,
/// changed or removed as templates are made, tagged and deleted and as
/// the agents made from them come and go, until the client cancels.
/// Where the request's `arguments` is `true` each template listed carries
/// its template's arguments: whoever may see the template may see them,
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
    if !judge::agents_templates::holds(&standing, Over::List) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let source = Templates {
        civilization,
        standing: &standing,
        filter: &frame.filter,
        arguments: frame.arguments,
    };
    stream::listing(scope, civilization, &[Kind::AgentsTemplates, Kind::Agents, Kind::Tools, Kind::Tools], frame.count, &source, Frame::from)
    .await
}

/// The templates as the caller may list them now.
struct Templates<'a> {
    civilization: &'a Civilization,
    standing: &'a Standing,
    filter: &'a Filter,
    /// Whether the request asked for the templates' arguments.
    arguments: bool,
}

impl Source for Templates<'_> {
    type Key = String;
    type Item = Listed;
    type Error = store::Error;

    fn read(&self) -> impl Future<Output = Result<Vec<(String, Listed)>, store::Error>> + Send {
        async move {
            let (all, held) = {
                let mut conn = self.civilization.store.acquire().await?;
                let all = agents_templates::all(&mut conn).await?;
                let held = store::in_use::agents_templates(&mut conn).await?;
                (all, held)
            };
            let mut listed = Vec::new();
            for record in &all {
                let in_use = in_use(&held, record);
                if !judge::agents_templates::over(self.standing, Over::List, record, in_use) || !filter::agents_templates::test(self.filter, record, in_use) {
                    continue;
                }
                listed.push((record.id.clone(), record.report(self.arguments)));
            }
            Ok(listed)
        }
    }
}
