//! `diverge run logs …`.
//!
//! The requests over logs: what the civilization keeps of an agent, a
//! tool or an account. One file per request: the tree of files is the
//! tree of subcommands.

use clap::Subcommand;

use crate::run::{Emitter, Error, Target};

pub mod list;

/// The requests over logs.
#[derive(Debug, Clone, PartialEq, Eq, Subcommand)]
pub enum Logs {
    /// Reading a log, narrowed, and perhaps watching it: an agent's, a
    /// tool's or an account's, the subject named.
    List(list::Arguments),
}

/// The request put, by its subcommand.
pub async fn run(command: Logs, target: &Target<'_>, emitter: &mut Emitter) -> Result<(), Error> {
    match command {
        Logs::List(arguments) => list::run(arguments, target, emitter).await,
    }
}
