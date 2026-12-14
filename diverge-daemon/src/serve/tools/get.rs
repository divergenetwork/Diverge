//! Getting one dependency tool.

use diverge_sdk::daemon::endpoints::dependency_tools::get::client::request;
use diverge_sdk::daemon::endpoints::dependency_tools::get::server::response::Frame;
use diverge_sdk::daemon::grant::dependency_tools::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{load, resolve};
use crate::daemon::Daemon;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;

/// Answer the get and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Daemon) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `get` grant at all; `NotFound`; `Forbidden` for
/// a tool the grants do not reach; `Forbidden` for a request whose
/// `arguments` is `true` and a tool no `arguments` grant reaches; else
/// the tool as a list reports it, its template's arguments with it
/// exactly when the request's `arguments` is `true`.
async fn serve(frame: request::Frame, who: Who, daemon: &Daemon) -> Result<Frame, store::Error> {
    let mut conn = daemon.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::dependency_tools::holds(&standing, Over::Get) {
        return Ok(Frame::Forbidden);
    }
    let Some((tool, _)) = resolve(&mut conn, daemon, &frame.dependency, false).await? else {
        return Ok(Frame::NotFound);
    };
    let Some(loaded) = load(&mut conn, daemon, &tool).await? else {
        return Ok(Frame::NotFound);
    };
    if !judge::dependency_tools::over(&standing, Over::Get, &loaded.facts(&tool)) {
        return Ok(Frame::Forbidden);
    }
    if frame.arguments && !judge::dependency_tools::over(&standing, Over::Arguments, &loaded.facts(&tool)) {
        return Ok(Frame::Forbidden);
    }
    let mut reported = loaded.report(&tool, frame.arguments);
    reported.exposures = daemon.exposures.shown(crate::containers::ToolKey::Dependency(tool.id)).await;
    Ok(Frame::Found(reported))
}
