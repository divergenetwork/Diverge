//! Deleting one of the civilization's identities.

use diverge_sdk::civilization::endpoints::identities::delete::client::request;
use diverge_sdk::civilization::endpoints::identities::delete::server::response::Frame;
use diverge_sdk::civilization::endpoints::identities::list::server::response::Source;
use diverge_sdk::civilization::grant::identities::Over;
use diverge_sdk::identities::Name;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::held;
use crate::civilization::Civilization;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;

/// Answer the delete and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `delete` grant at all; `Error` for files that could
/// not be read; `NotFound` for an identity the civilization does not have;
/// `Forbidden` for one the grants do not reach; `Own` for the one the
/// civilization is, wherever it is kept; `Filesystem` for one that is a file
/// alone; else the identity gone from the database, its tags staying.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let found = {
        // Let go before the delete, which has a connection of its own and
        // may wait for a refresh.
        let mut conn = civilization.store.acquire().await?;
        let Some(standing) = Standing::of(&mut conn, who).await? else {
            return Ok(Frame::Forbidden);
        };
        if !judge::identities::holds(&standing, Over::Delete) {
            return Ok(Frame::Forbidden);
        }
        let found = match held(&mut conn, civilization).await? {
            Ok(identities) => identities
                .into_iter()
                .find(|identity| identity.issuer == frame.identity.issuer && identity.subject == frame.identity.subject),
            Err(error) => return Ok(Frame::Error(reply::failure(&error))),
        };
        let Some(identity) = found else {
            return Ok(Frame::NotFound);
        };
        if !judge::identities::over(&standing, Over::Delete, &identity) {
            return Ok(Frame::Forbidden);
        }
        identity
    };
    if civilization.authenticator.own() == Some(&frame.identity) {
        return Ok(Frame::Own);
    }
    if found.source == Source::Filesystem {
        return Ok(Frame::Filesystem);
    }
    let name = Name { issuer: found.issuer, subject: found.subject };
    Ok(match civilization.authenticator.identities().remove(&name).await {
        Ok(true) => Frame::Deleted,
        Ok(false) => Frame::NotFound,
        Err(error) => Frame::Error(reply::failure(&error)),
    })
}
