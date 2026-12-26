//! The tree of a directory in a volume, at rest.

use diverge_sdk::civilization::endpoints::volumes::filetree::client::request;
use diverge_sdk::civilization::endpoints::volumes::filetree::server::response::Frame;
use diverge_sdk::civilization::grant::volumes::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Located, locate};
use crate::content;
use crate::civilization::Civilization;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;
use crate::content::Found;
use crate::volumes;

/// Answer the filetree and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    // The client's cancel, or its connection gone, lets the walk go,
    // which cancels it at its provider: nothing here is held across
    // it, and nothing is answered but the finish.
    let answer = tokio::select! {
        answer = serve(frame, who, civilization) => Some(answer),
        _ = scope.over() => None,
    };
    match answer {
        Some(Ok(answer)) => reply::reply(&scope, &answer).await,
        Some(Err(error)) => reply::reply(&scope, &Frame::Error(reply::failure(&error))).await,
        None => {}
    }
    scope.send_response_finish().await;
}

/// `Forbidden` with no `filetree` grant at all; `NotFound`; `Error`
/// for a provider that could not be asked; `Forbidden` for a volume
/// the grants do not reach; `Held` while a running container has it
/// or an operation is on it; `NotFound` for a path at which nothing
/// is; `NotDirectory` for a file; else the directory's tree, every
/// directory in it `changes` false — a volume at rest changes
/// nothing.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::volumes::holds(&standing, Over::Filetree) {
        return Ok(Frame::Forbidden);
    }
    let listed = match locate(&mut conn, civilization, &frame.volume).await? {
        Located::Volume(listed) => listed,
        Located::None => return Ok(Frame::NotFound),
        Located::Failed(error) => return Ok(Frame::Error(reply::failure(&error))),
    };
    drop(conn);
    if !judge::volumes::over(&standing, Over::Filetree, &listed) {
        return Ok(Frame::Forbidden);
    }
    if volumes::held(civilization, &frame.volume).await {
        return Ok(Frame::Held);
    }
    if content::inside(&frame.path).is_err() {
        return Ok(Frame::NotFound);
    }
    Ok(match volumes::entry_at(civilization, &frame.volume, &frame.path).await {
        Ok(Found::Directory(mut nodes)) => {
            volumes::with_changes(&mut nodes, false);
            Frame::Tree(nodes)
        }
        Ok(Found::File(_)) => Frame::NotDirectory,
        Ok(Found::Missing) | Err(volumes::Fail::NotFound) => Frame::NotFound,
        Err(volumes::Fail::Held) => Frame::Held,
        Err(fail) => Frame::Error(fail.error()),
    })
}
