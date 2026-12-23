//! Creating a volume.

use diverge_sdk::civilization::endpoints::volumes::create::client::request;
use diverge_sdk::civilization::endpoints::volumes::create::server::response::Frame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::civilization::Civilization;
use crate::judge::{self, Standing, Who};
use crate::serve::{inner, reply};
use crate::store;
use crate::volumes::{self, Made};

/// Answer the create and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` without the `create` make; `NoProvider` for a provider
/// not on record; `Error` for one not connected; `Unsupported` for
/// one whose cached capabilities keep no volume, or none of the mode
/// asked, which is not asked; `Exists` for a name the provider lists
/// already; `InsufficientCapacity` as the provider says; else
/// `Created`.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::volumes::create(&standing) {
        return Ok(Frame::Forbidden);
    }
    if !inner::on_record(civilization, &frame.provider) {
        return Ok(Frame::NoProvider);
    }
    drop(conn);
    let unsupported = civilization
        .live
        .capabilities(&frame.provider)
        .await
        .is_some_and(|info| !info.capabilities.volume(frame.mode).is_some_and(|mode| mode.create));
    if unsupported {
        return Ok(Frame::Unsupported);
    }
    let listed = match volumes::list(civilization, &frame.provider).await {
        Ok(listed) => listed,
        Err(fail) => return Ok(Frame::Error(fail.error())),
    };
    if listed.iter().any(|volume| volume.name == frame.name) {
        return Ok(Frame::Exists);
    }
    Ok(match volumes::create(civilization, &frame.provider, frame.name, frame.bytes, frame.mode).await {
        Ok(Made::Created) => Frame::Created,
        Ok(Made::InsufficientCapacity) => Frame::InsufficientCapacity,
        Err(volumes::Fail::Unsupported(_)) => Frame::Unsupported,
        Err(fail) => Frame::Error(fail.error()),
    })
}
