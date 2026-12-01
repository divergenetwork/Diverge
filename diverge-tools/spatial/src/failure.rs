//! Why a tool call did not do what it was asked.

use std::fmt;

/// A tool call's failure, said to the calling agent as the tool's
/// error result: the request was the tool's to serve, and the agent
/// should read why it was not done.
#[derive(Debug)]
pub enum Failure {
    /// The tool's parameters are not what it takes.
    Parameters(String),
    /// The arguments are not a plane: said at registration, and never
    /// after, because a plane that failed does not serve.
    Arguments(String),
    /// There is no building with this slug; the answer names the ones
    /// there are.
    NoBuilding { slug: String, known: Vec<String> },
    /// The caller is not an agent of this daemon's, so the world has
    /// nowhere to put it. Read-only requests are served; a move is not.
    NoCaller,
    /// The caller stands nowhere yet: `enter` or `move` first.
    Unplaced,
    /// The daemon has no agent matching the caller the proxy attested:
    /// the caller's own record was removed while it was running.
    NoAgent,
    /// The daemon refused the tag: the grant this tool declared at its
    /// registration does not reach that agent or that tag. Nothing
    /// changed.
    Refused { tag: String, why: String },
    /// The daemon could not be reached, or answered its own failure.
    Daemon(String),
    /// The positions could not be read or written.
    Store(String),
}

impl fmt::Display for Failure {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Failure::Parameters(why) => write!(f, "the parameters are not what this tool takes: {why}"),
            Failure::Arguments(why) => write!(f, "the arguments are not a plane: {why}"),
            Failure::NoBuilding { slug, known } => write!(f, "there is no building {slug:?}; the buildings are {}", known.join(", ")),
            Failure::NoCaller => write!(f, "only an agent can stand somewhere: this caller is not one, so the world has nowhere to put it. `world` is read by anyone"),
            Failure::Unplaced => write!(f, "the caller stands nowhere yet: `enter` a building, or `move` to a point, first"),
            Failure::NoAgent => write!(f, "the daemon holds no agent for this caller, so its place cannot be recorded"),
            Failure::Refused { tag, why } => write!(f, "the daemon refused the tag {tag:?}: {why}. Nothing changed"),
            Failure::Daemon(why) => write!(f, "the daemon could not be reached or answered a failure: {why}"),
            Failure::Store(why) => write!(f, "the positions could not be read or written: {why}"),
        }
    }
}

impl std::error::Error for Failure {}

impl From<sqlx::Error> for Failure {
    fn from(error: sqlx::Error) -> Self {
        Failure::Store(error.to_string())
    }
}
