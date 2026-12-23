//! Measuring a volume.

use diverge_sdk::civilization::endpoints::volumes::stat::client::request;
use diverge_sdk::civilization::endpoints::volumes::stat::server::response::Frame;
use diverge_sdk::civilization::grant::volumes::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Located, locate};
use crate::civilization::Civilization;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;
use crate::volumes;

/// Answer the stat and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `stat` grant at all; `NotFound`; `Error` for a
/// provider that could not be asked; `Forbidden` for a volume the
/// grants do not reach; `Held` while a running container has it or
/// an operation is on it; else the bytes used and the `dirhash`.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::volumes::holds(&standing, Over::Stat) {
        return Ok(Frame::Forbidden);
    }
    let listed = match locate(&mut conn, civilization, &frame.volume).await? {
        Located::Volume(listed) => listed,
        Located::None => return Ok(Frame::NotFound),
        Located::Failed(error) => return Ok(Frame::Error(reply::failure(&error))),
    };
    drop(conn);
    if !judge::volumes::over(&standing, Over::Stat, &listed) {
        return Ok(Frame::Forbidden);
    }
    if volumes::held(civilization, &frame.volume).await {
        return Ok(Frame::Held);
    }
    Ok(match volumes::stat(civilization, &frame.volume).await {
        Ok(stat) => Frame::Stat(stat),
        Err(volumes::Fail::Held) => Frame::Held,
        Err(volumes::Fail::NotFound) => Frame::NotFound,
        Err(fail) => Frame::Error(fail.error()),
    })
}
