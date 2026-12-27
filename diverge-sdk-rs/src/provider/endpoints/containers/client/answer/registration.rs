//! The container's registration, served by the caller: its
//! dependencies deployed.

use std::sync::Arc;

use super::send::{Stop, finish, respond};
use crate::provider::client::Registrar;
use crate::wire::client::handle::Handle;
use crate::shared::containers::dependencies::Template;
use crate::shared::containers::registration::response;

/// One frame, deployed or the caller's refusal, then the finish.
pub(crate) async fn registration<T: Registrar>(
    handle: &Handle,
    scope: u32,
    channel: u32,
    id: String,
    dependencies: Vec<Template>,
    registrar: Arc<T>,
) -> Result<(), Stop> {
    let frame = match registrar.register(id, dependencies).await {
        Ok(()) => response::Frame::Deployed,
        Err(error) => response::Frame::Error(error),
    };
    respond(handle, scope, channel, &frame).await?;
    finish(handle, scope, channel).await
}
