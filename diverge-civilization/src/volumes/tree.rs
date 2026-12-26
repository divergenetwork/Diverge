//! A volume's tree, walked at rest, and what is at a path in it.

use diverge_sdk::civilization::reference;
use diverge_sdk::provider::endpoints::volumes::filetree::client::{execute, request};
use diverge_sdk::shared::filetree::response::Node;

use super::{Fail, provider};
use crate::civilization::Civilization;
use crate::content::{Found, found};

/// The tree of the directory at `path` in the volume, as the provider
/// walks it once at rest; the root for an empty path.
pub async fn tree(civilization: &Civilization, volume: &reference::Volume, path: &[String]) -> Result<Vec<Node>, Fail> {
    let handle = provider::handle(civilization, &volume.provider).await?;
    let request = request::Frame {
        name: volume.name.clone(),
        path: path.to_vec(),
    };
    match execute::execute(&handle, &request).await {
        Ok(nodes) => Ok(nodes),
        Err(execute::ExecuteError::Mounted | execute::ExecuteError::FuseServed | execute::ExecuteError::Held) => Err(Fail::Held),
        Err(execute::ExecuteError::Unsupported) => Err(Fail::Unsupported("the provider keeps no volume".to_string())),
        Err(execute::ExecuteError::Provider(error)) => Err(Fail::refusal(&error)),
        Err(error) => Err(Fail::failed(&error)),
    }
}

/// What is at `path` in the volume: the parent walked, and the entry
/// found in it; the root itself for an empty path.
pub async fn entry_at(civilization: &Civilization, volume: &reference::Volume, path: &[String]) -> Result<Found, Fail> {
    let Some((name, parent)) = path.split_last() else {
        return Ok(Found::Directory(tree(civilization, volume, &[]).await?));
    };
    let siblings = match tree(civilization, volume, parent).await {
        Ok(siblings) => siblings,
        Err(Fail::NotFound) => return Ok(Found::Missing),
        Err(error) => return Err(error),
    };
    Ok(found(&siblings, name))
}

/// Every directory in `nodes` with `changes` as given, through the
/// whole tree.
pub fn with_changes(nodes: &mut [Node], changes: bool) {
    for node in nodes {
        if let Node::Directory {
            changes: own, children, ..
        } = node
        {
            *own = changes;
            with_changes(children, changes);
        }
    }
}
