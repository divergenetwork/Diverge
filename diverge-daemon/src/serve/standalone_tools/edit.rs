//! Editing a tool: a patch to its name, its own provider and its
//! own mounts — while its container runs, to its FUSE mounts alone,
//! and only by addition. Nothing of its template's is reached.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::standalone_tools::edit::client::request::{self, Editable};
use diverge_sdk::daemon::endpoints::standalone_tools::edit::server::response::Frame;
use diverge_sdk::daemon::grant::standalone_tools::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{reaches, resolve};
use crate::containers::ToolKey;
use crate::daemon::{Daemon, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::inner::{self, Checked, Mounted, Outcome, Which};
use crate::serve::reply;
use crate::store::{self, tools, tools_templates};

/// Answer the edit and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `edit` grant at all; `NotFound`; `Forbidden`
/// for a tool the grants do not reach; the `patch` error for a patch that could
/// not be applied or a result that is not a tool's editable members;
/// `Active` for a result that, while the tool's container runs,
/// differs in anything but FUSE mounts added — the name, the
/// provider, the volume mounts, a FUSE mount removed, replaced or
/// reordered; the error for a provider that is not there, a provider
/// named beside a template that names one, or volumes named with no
/// provider in effect — see [`pin`](inner::pin); `InUse` for a
/// name a standalone or a connected tool has, as
/// [`tool_names`](crate::store::tool_names) states; else the tool as
/// the result states, whole or not at all.
///
/// The rules of an edit while the container runs are the agents
/// edit's, see [`agents::edit`](crate::serve::agents::edit): the run's
/// edit lock first and the record read under it; additions to the
/// FUSE lists the one change allowed; the additions checked as a
/// create's mounts are; the transaction let go and each addition
/// served and asked of the tool's provider, waited for; what the
/// provider mounted persisted, the first refusal or failure ending
/// the edit after it.
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::standalone_tools::holds(&standing, Over::Edit) {
        return Ok(Frame::Forbidden);
    }
    let Some(tool) = resolve(&mut tx, &frame.tool, true).await? else {
        return Ok(Frame::NotFound);
    };
    let run = daemon.live.tool_run(ToolKey::Record(tool.id)).await;
    // The lock first, then the record again under it: an edit
    // persisted while the lock was waited for is what this one
    // patches.
    let locked = run.clone();
    let _edits = match &locked {
        Some(run) => Some(run.edits.lock().await),
        None => None,
    };
    let tool = match &run {
        Some(_) => match resolve(&mut tx, &frame.tool, true).await? {
            Some(tool) => tool,
            None => return Ok(Frame::NotFound),
        },
        None => tool,
    };
    if !reaches(&mut tx, daemon, &standing, Over::Edit, &tool).await? {
        return Ok(Frame::Forbidden);
    }
    let Some(template) = tools_templates::by_id(&mut tx, &tool.template, false).await? else {
        return Ok(Frame::Error(reply::failure(&"the tool's template is none the daemon has")));
    };
    let current = Editable {
        name: tool.name.clone(),
        provider: tool.provider.clone(),
        volume_mounts: tool.volume_mounts.clone(),
        fuse_file_mounts: tool.fuse_file_mounts.clone(),
        fuse_directory_mounts: tool.fuse_directory_mounts.clone(),
        expose: tool.expose.clone(),
    };
    let result = match inner::patched(&current, &frame.patch) {
        Ok(result) => result,
        Err(what) => return Ok(Frame::Error(reply::patch(&what))),
    };
    // The tool's own exposures are the record's and not the run's: a
    // result that changes them is taken running or not, held to what
    // a list of them may be.
    let exposes = result.expose.clone();
    let exposes_changed = exposes != current.expose;
    if exposes_changed && let Some(why) = crate::exposures::check(&mut tx, &exposes).await? {
        return Ok(Frame::Error(reply::failure(&why)));
    }
    let mounts_changed = result.provider != current.provider
        || result.volume_mounts != current.volume_mounts
        || result.fuse_file_mounts != current.fuse_file_mounts
        || result.fuse_directory_mounts != current.fuse_directory_mounts;
    let added = match &run {
        None => None,
        Some(_) => {
            if result.name != current.name || result.provider != current.provider || result.volume_mounts != current.volume_mounts {
                return Ok(Frame::Active);
            }
            match inner::additions(&current.fuse_file_mounts, &result.fuse_file_mounts, &current.fuse_directory_mounts, &result.fuse_directory_mounts) {
                Some(added) => Some(added),
                None => return Ok(Frame::Active),
            }
        }
    };
    // What the result names is the tool's own, beside the template's.
    let pin = match inner::pin(template.template.provider.as_ref(), result.provider.as_ref(), &result.volume_mounts) {
        Ok(pin) => pin,
        Err(why) => return Ok(Frame::Error(reply::failure(&why))),
    };
    if mounts_changed {
        match inner::providers(&mut tx, pin.as_ref(), &result.fuse_file_mounts, &result.fuse_directory_mounts).await? {
            Checked::Ok(()) => {}
            Checked::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
        }
        match inner::mounts(&mut tx, Some(&standing), daemon, pin.as_ref(), &result.fuse_file_mounts, &result.fuse_directory_mounts).await? {
            Mounted::Ok => {}
            Mounted::Forbidden => return Ok(Frame::Forbidden),
            Mounted::Error(error) => return Ok(Frame::Error(reply::failure(&error))),
            Mounted::Unsupported(what) => return Ok(Frame::Error(reply::unsupported(&what))),
        }
    }
    let Some((run, (files, directories))) = run.zip(added) else {
        // Not running: the result is the tool, whole or not at all.
        let columns = tools::Columns {
            name: result.name,
            provider: result.provider,
            volume_mounts: result.volume_mounts,
            fuse_file_mounts: result.fuse_file_mounts,
            fuse_directory_mounts: result.fuse_directory_mounts,
            expose: exposes,
        };
        if let tools::Updated::InUse = tools::update(&mut tx, tool.id, tool.name.as_deref(), &columns).await? {
            return Ok(Frame::InUse);
        }
        // The exposures as the result has them are opened before the
        // commit: one that cannot be, or that another exposure of the
        // daemon's has the place of, is an edit not made.
        let trial = match exposes_changed {
            true => match crate::exposures::trial(daemon, &mut tx, ToolKey::Record(tool.id)).await? {
                Ok(trial) => Some(trial),
                Err(why) => return Ok(Frame::Error(reply::failure(&why))),
            },
            false => None,
        };
        tx.commit().await?;
        daemon.live.changed(Kind::StandaloneTools);
        daemon.live.changed(Kind::Agents);
        daemon.live.changed(Kind::Volumes);
        if let Some(trial) = trial {
            trial.settle(daemon).await;
        }
        return Ok(Frame::Edited);
    };
    if files.is_empty() && directories.is_empty() {
        if !exposes_changed {
            return Ok(Frame::Edited);
        }
        // Running, and only the exposures changed: written as the
        // record's, with nothing asked of the tool's provider.
        let columns = tools::Columns {
            name: current.name.clone(),
            provider: current.provider,
            volume_mounts: current.volume_mounts,
            fuse_file_mounts: current.fuse_file_mounts,
            fuse_directory_mounts: current.fuse_directory_mounts,
            expose: exposes,
        };
        if let tools::Updated::InUse = tools::update(&mut tx, tool.id, current.name.as_deref(), &columns).await? {
            return Ok(Frame::InUse);
        }
        // The exposures as the result has them are opened before the
        // commit: one that cannot be, or that another exposure of the
        // daemon's has the place of, is an edit not made.
        let trial = match exposes_changed {
            true => match crate::exposures::trial(daemon, &mut tx, ToolKey::Record(tool.id)).await? {
                Ok(trial) => Some(trial),
                Err(why) => return Ok(Frame::Error(reply::failure(&why))),
            },
            false => None,
        };
        tx.commit().await?;
        daemon.live.changed(Kind::StandaloneTools);
        if let Some(trial) = trial {
            trial.settle(daemon).await;
        }
        return Ok(Frame::Edited);
    }
    // Nothing is written yet; the provider is waited for with no
    // transaction open.
    drop(tx);
    let mut made_files = current.fuse_file_mounts;
    let mut made_directories = current.fuse_directory_mounts;
    let mut made = 0usize;
    let mut failure = None;
    for (mount, directory) in files.iter().map(|mount| (mount, false)).chain(directories.iter().map(|mount| (mount, true))) {
        match inner::runtime_mount(daemon, &run.mounts, Which::Tool(&run.handle), mount, directory).await {
            Outcome::Mounted => {
                made += 1;
                if directory {
                    made_directories.push(mount.clone());
                } else {
                    made_files.push(mount.clone());
                }
            }
            Outcome::Refused(refusal) => {
                failure = Some(Frame::Error(reply::mount(&refusal)));
                break;
            }
            Outcome::Failed(what) => {
                failure = Some(Frame::Error(reply::failure(&what)));
                break;
            }
        }
    }
    if made > 0 {
        let mut tx = daemon.store.begin().await?;
        let columns = tools::Columns {
            name: current.name.clone(),
            provider: current.provider,
            volume_mounts: current.volume_mounts,
            fuse_file_mounts: made_files,
            fuse_directory_mounts: made_directories,
            // What was made is what persists of the mounts; the
            // exposures are the record's, and persist as asked.
            expose: exposes,
        };
        if let tools::Updated::InUse = tools::update(&mut tx, tool.id, current.name.as_deref(), &columns).await? {
            return Ok(Frame::InUse);
        }
        // The exposures as the result has them are opened before the
        // commit: one that cannot be, or that another exposure of the
        // daemon's has the place of, is an edit not made.
        let trial = match exposes_changed {
            true => match crate::exposures::trial(daemon, &mut tx, ToolKey::Record(tool.id)).await? {
                Ok(trial) => Some(trial),
                Err(why) => return Ok(Frame::Error(reply::failure(&why))),
            },
            false => None,
        };
        tx.commit().await?;
        daemon.live.changed(Kind::StandaloneTools);
        daemon.live.changed(Kind::Agents);
        daemon.live.changed(Kind::Volumes);
        if let Some(trial) = trial {
            trial.settle(daemon).await;
        }
    }
    Ok(failure.unwrap_or(Frame::Edited))
}
