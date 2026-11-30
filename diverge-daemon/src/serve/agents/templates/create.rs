//! Creating a agent template.

use diverge_sdk::daemon::endpoints::agents::templates::create::client::request;
use diverge_sdk::daemon::endpoints::agents::templates::create::server::response::Frame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::daemon::{Daemon, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::inner::{self, Checked, Mounted};
use crate::serve::reply;
use crate::store::{self, agents_templates};
use crate::store::hash;

/// Answer the create and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Daemon) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` without the `create` grant; else the template's id —
/// the hash of its own compact JSON — with `Created` when the daemon
/// made it, or made it again after a delete, and `Exists` when it was
/// there, the same id either way.
///
/// What the template names of a provider and of mounts is checked
/// before it is made, as an agent's or a tool's create checks its
/// own: the provider and every mount's provider on record, every
/// volume listed and served as the mount asks, and the caller holding
/// `mount` over each. A template that names none of them is asked
/// nothing.
async fn serve(frame: request::Frame, who: Who, daemon: &Daemon) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::agents_templates::create(&standing) {
        return Ok(Frame::Forbidden);
    }
    let named = &frame.template;
    match inner::providers(&mut tx, named.provider.as_ref(), &named.fuse_file_mounts, &named.fuse_directory_mounts).await? {
        Checked::Ok(()) => {}
        Checked::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
    }
    match inner::mounts(&mut tx, &standing, daemon, named.provider.as_ref(), &named.fuse_file_mounts, &named.fuse_directory_mounts).await? {
        Mounted::Ok => {}
        Mounted::Forbidden => return Ok(Frame::Forbidden),
        Mounted::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
        Mounted::Unsupported(what) => return Ok(Frame::Error(reply::unsupported(&what))),
    }
    let id = hash::template_id(&frame.template.hashed()).map_err(store::Error::Json)?;
    let new = agents_templates::New {
        id: id.clone(),
        template: frame.template,
        creator: standing.creator.clone(),
    };
    let made = agents_templates::create(&mut tx, &new).await?;
    tx.commit().await?;
    daemon.live.changed(Kind::AgentsTemplates);
    Ok(match made {
        agents_templates::Created::Created => Frame::Created(id),
        agents_templates::Created::Exists => Frame::Exists(id),
    })
}
