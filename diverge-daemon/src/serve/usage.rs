//! How much a deployed container is using, asked of its provider.
//!
//! What the eight usage requests share — `memory_usage` and
//! `disk_usage` of an agent, a standalone tool, a dependency tool and
//! a connected standalone tool: which of the two counts is asked, and
//! the provider's answer made the daemon's. The rules are
//! [`usage`](diverge_sdk::daemon::usage)'s, and what is here keeps
//! three of them:
//!
//! 1. **The run that is up, as it is handed in.** Nothing here looks
//!    for a container or starts one: a handler that found no run
//!    answered `NotDeployed` and did not come here.
//! 2. **Not a use.** The run is not touched and nothing holds it: a
//!    count asked for puts off no idle container's end.
//! 3. **Passed on.** The provider's count is the answer, its
//!    `Unsupported` is the answer, and its error is the answer; an
//!    ask that got no answer is the daemon's error, in its words.

use std::fmt::Display;

use diverge_sdk::daemon::usage::Frame;
use diverge_sdk::shared::containers::usage::response;

use crate::containers::{AgentRun, ToolRun};
use crate::serve::reply;

/// Which of a container's two counts is asked.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Which {
    /// The memory it is using.
    Memory,
    /// What it has written to its own disk.
    Disk,
}

/// The count of an agent's run: rules 2 and 3.
pub async fn of_agent(run: &AgentRun, which: Which) -> Frame {
    passed(match which {
        Which::Memory => run.handle.memory_usage().await,
        Which::Disk => run.handle.disk_usage().await,
    })
}

/// The count of a tool's run: rules 2 and 3.
pub async fn of_tool(run: &ToolRun, which: Which) -> Frame {
    passed(match which {
        Which::Memory => run.handle.memory_usage().await,
        Which::Disk => run.handle.disk_usage().await,
    })
}

/// Rule 3: the provider's answer, as the daemon's.
fn passed(asked: Result<response::Frame, impl Display>) -> Frame {
    match asked {
        Ok(response::Frame::Usage(usage)) => Frame::Usage(usage),
        Ok(response::Frame::Unsupported) => Frame::Unsupported,
        Ok(response::Frame::Error(error)) => Frame::Error(error),
        Err(error) => Frame::Error(reply::failure(&error)),
    }
}
