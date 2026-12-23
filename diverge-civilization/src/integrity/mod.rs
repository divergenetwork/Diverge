//! The civilization's state made whole at its start, after a civilization that
//! ended without stopping.
//!
//! A civilization that is stopped takes every run down and says so in its
//! log, frees what the run held, and only then lets the root go. One
//! that is killed does none of it. What it leaves in Postgres is
//! whole all the same, since every write of more than one row is one
//! transaction; what it leaves torn is outside Postgres, or is a row
//! that speaks of a run that lived in memory alone. [`run`] mends
//! all of that, once, before the civilization is built: before any provider
//! is dialled and before the port is listened on, so nothing is live
//! beside a log that is not whole. It is the same pass after a clean
//! stop, where it finds nothing to do.
//!
//! # The rules, in order
//!
//! 1. **A log folder with no record is removed** — see [`orphans`]. A
//!    delete commits its transaction and then removes the folder, so
//!    a death between the two leaves the folder.
//! 2. **Every agent's log written by 1.0.2 is brought forward** — see
//!    [`upgrade`]: its `usage` items, a kind 1.0.3 no longer has, are
//!    removed and the rest renumbered, once for the whole civilization. It
//!    exists for logs written by 1.0.2, and is deleted in a later
//!    release.
//! 3. **Every agent's and tool's log written before 1.0.8 has its
//!    errors counted** — see [`counts`]: each error item given its
//!    `count` and `latest`, and each run of the same error in an
//!    agent's log counted on its first, once for the whole civilization. It
//!    exists for logs written before 1.0.8.
//! 4. **Every log's files are made whole** — see
//!    [`logs::repair`](crate::logs::repair). A death under an append
//!    tears the end of `log` or of `index`; one under a count leaves
//!    the latest entry naming the old length.
//! 5. **Every run a log still holds deployed is closed** — see
//!    [`close`]. Its open asks are answered interrupted, `inactive`
//!    is kept where it was working, and `undeployed` is kept with the
//!    reason [`CivilizationDied`](diverge_sdk::civilization::lifecycle::Reason::CivilizationDied):
//!    what the run's own end would have kept, in its order.
//! 6. **The record of a run so closed is told it went down**: its
//!    `last_deployed`, and its `last_active` where it was working,
//!    are now.
//!
//! Rule 1 is done before the folders are walked; rules 2 to 6 are
//! done folder by folder, in that order within one folder, many
//! folders at once — rule 2 on the agents' folders alone, rules 2 and
//! 3 each only until its pass has once been done whole.
//!
//! # What it does not mend
//!
//! A volume's tags, where the provider that held the volume no longer
//! has it: which volumes there are is the providers' to say, and none
//! is dialled yet. Those are swept when each provider's listing is
//! whole, once per connection: see
//! [`volumes::watch`](crate::volumes::watch).
//!
//! # A failure
//!
//! The store refusing, or a log's file that cannot be read or cut, is
//! the pass's failure and the start's: the civilization does not run beside
//! a log it would append to blindly. The error names the file.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod close;
mod counts;
mod error;
mod orphans;
mod run;
mod upgrade;

pub use close::*;
pub use counts::*;
pub use error::*;
pub use orphans::*;
pub use run::*;
pub use upgrade::*;
