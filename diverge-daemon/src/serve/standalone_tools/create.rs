//! Creating a tool from a template.

use diverge_sdk::daemon::endpoints::standalone_tools::create::client::request;
use diverge_sdk::daemon::endpoints::standalone_tools::create::server::response::Frame;
use diverge_sdk::daemon::grant::standalone_tools::Make;
use std::sync::Arc;

use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::containers::{self, images};
use crate::daemon::{Daemon, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::inner::{self, Checked, Mounted};
use crate::serve::reply;
use crate::store::{self, tools, tools_templates};

/// Answer the create and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` without the `create` grant; the error for a template or a provider that is
/// not there; `InUse` for a name a standalone or a connected tool
/// has, as [`tool_names`](crate::store::tool_names) states; else the
/// tool made, its index the next for its template,
/// nothing running: the container runs while an attached agent is
/// active.
///
/// The template's image is held to its document before anything is
/// made, and before the transaction that makes it begins, so nothing
/// of the store is held while a provider or a daemon is waited for:
///
/// 1. The grant and the template are read first, on a connection
///    given back at once; a caller without the grant, or a template
///    that is not there, is answered then, and nothing is asked.
/// 2. The image's document is found as [`images::document`] finds it —
///    the record, else whoever holds the image, the document then
///    left on record. An image with none is the `image` error.
/// 3. A document that is an agent's is the `image` error too: a tool
///    is made of a tool's image, any tool's — one an agent's program
///    also declares as a dependency among them. The image's `scope`
///    is not read here.
/// 4. Then the create, as stated above, its checks made again in its
///    own transaction.
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    // Rule 1.
    let image = {
        let mut conn = daemon.store.acquire().await?;
        let Some(standing) = Standing::of(&mut conn, who.clone()).await? else {
            return Ok(Frame::Forbidden);
        };
        if !judge::standalone_tools::make(&standing, Make::Create) {
            return Ok(Frame::Forbidden);
        }
        let Some(template) = tools_templates::by_id(&mut conn, &frame.inner.template, false).await? else {
            return Ok(Frame::Error(reply::failure(&"the tool template named is none the daemon has")));
        };
        containers::image(&template.template.image)
    };
    // Rules 2 and 3.
    let document = match images::document(daemon, &image).await? {
        Err(why) => return Ok(Frame::Error(reply::image(&why))),
        Ok(document) => {
            if document.agent().is_some() {
                return Ok(Frame::Error(reply::image("the image's document is an agent's, and a tool is made of a tool's image")));
            }
            document
        }
    };
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::standalone_tools::make(&standing, Make::Create) {
        return Ok(Frame::Forbidden);
    }
    let inner = frame.inner;
    let Some(template) = tools_templates::by_id(&mut tx, &inner.template, false).await? else {
        return Ok(Frame::Error(reply::failure(&"the tool template named is none the daemon has")));
    };
    // What the image needs and what the template adds is a limit.
    if let Err(why) = images::limits(&document, template.template.extra_memory, template.template.extra_disk) {
        return Ok(Frame::Error(reply::image(&why)));
    }
    // What the create names is its own, beside the template's.
    let pin = match inner::pin(template.template.provider.as_ref(), inner.provider.as_ref(), &inner.volume_mounts) {
        Ok(pin) => pin,
        Err(why) => return Ok(Frame::Error(reply::failure(&why))),
    };
    match inner::providers(&mut tx, pin.as_ref(), &inner.fuse_file_mounts, &inner.fuse_directory_mounts).await? {
        Checked::Ok(()) => {}
        Checked::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
    }
    match inner::mounts(&mut tx, Some(&standing), daemon, pin.as_ref(), &inner.fuse_file_mounts, &inner.fuse_directory_mounts).await? {
        Mounted::Ok => {}
        Mounted::Forbidden => return Ok(Frame::Forbidden),
        Mounted::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
        Mounted::Unsupported(what) => return Ok(Frame::Error(reply::unsupported(&what))),
    }
    // The tool's own exposures, held to what a list of them may be.
    if let Some(why) = crate::exposures::check(&mut tx, &frame.expose).await? {
        return Ok(Frame::Error(reply::failure(&why)));
    }
    let new = tools::New {
        template: inner.template,
        provider: inner.provider,
        volume_mounts: inner.volume_mounts,
        name: frame.name,
        fuse_file_mounts: inner.fuse_file_mounts,
        fuse_directory_mounts: inner.fuse_directory_mounts,
        expose: frame.expose,
        creator: standing.creator.clone(),
    };
    let id = match tools::create(&mut tx, &new).await? {
        tools::Created::Created(id, _) => {
            crate::database::register(&mut tx, crate::containers::Key::Tool(crate::containers::ToolKey::Record(id))).await?;
            id
        }
        tools::Created::Exists => return Ok(Frame::InUse),
    };
    // A tool is made only with every exposure of its open — its
    // template's, and its own — and at no place another exposure of
    // the daemon's has: opened before the commit, so that one that
    // cannot be is a tool never made.
    let trial = match crate::exposures::trial(daemon, &mut tx, crate::containers::ToolKey::Record(id)).await? {
        Ok(trial) => trial,
        Err(why) => return Ok(Frame::Error(reply::failure(&why))),
    };
    tx.commit().await?;
    daemon.live.changed(Kind::PostgresCompartments);
    daemon.live.changed(Kind::StandaloneTools);
    daemon.live.changed(Kind::Volumes);
    // What was opened is shown before the create is answered, so a
    // get that follows it shows each URL.
    trial.settle(daemon).await;
    Ok(Frame::Created)
}
