//! `diverge run accounts agents …`.
//!
//! The requests over the agents accounts hold: another civilization's agents,
//! which an account reaches this civilization's tools for. One file per
//! request.

use clap::Subcommand;

use crate::run::{Emitter, Error, Target};

pub mod attach;
pub mod create;
pub mod delete;
pub mod detach;
pub mod get;
pub mod list;
pub mod renew;
pub mod tag;
pub mod untag;

/// The requests over the agents accounts hold.
#[derive(Debug, Clone, PartialEq, Eq, Subcommand)]
pub enum Agents {
    /// Attaching a tool to an agent an account holds.
    Attach(attach::Arguments),
    /// Holding an agent for an account, or renewing one it holds.
    Create(create::Arguments),
    /// Deleting an agent an account holds.
    Delete(delete::Arguments),
    /// Detaching a tool from an agent an account holds.
    Detach(detach::Arguments),
    /// Getting one agent an account holds.
    Get(get::Arguments),
    /// Listing the agents accounts hold.
    List(list::Arguments),
    /// Renewing an agent an account holds.
    Renew(renew::Arguments),
    /// Putting tags on an agent an account holds.
    Tag(tag::Arguments),
    /// Taking tags off an agent an account holds.
    Untag(untag::Arguments),
}

/// The request put, by its subcommand.
pub async fn run(
    command: Agents,
    target: &Target<'_>,
    emitter: &mut Emitter,
) -> Result<(), Error> {
    match command {
        Agents::Attach(arguments) => attach::run(arguments, target, emitter).await,
        Agents::Create(arguments) => create::run(arguments, target, emitter).await,
        Agents::Delete(arguments) => delete::run(arguments, target, emitter).await,
        Agents::Detach(arguments) => detach::run(arguments, target, emitter).await,
        Agents::Get(arguments) => get::run(arguments, target, emitter).await,
        Agents::List(arguments) => list::run(arguments, target, emitter).await,
        Agents::Renew(arguments) => renew::run(arguments, target, emitter).await,
        Agents::Tag(arguments) => tag::run(arguments, target, emitter).await,
        Agents::Untag(arguments) => untag::run(arguments, target, emitter).await,
    }
}
