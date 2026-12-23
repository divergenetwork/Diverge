//! A transfer's destination, judged by its own grant.

use diverge_sdk::civilization::grant::{agents, tools, volumes};
use diverge_sdk::civilization::transfer::Destination;
use sqlx::PgConnection;

use crate::civilization::Civilization;
use crate::judge::{self, Standing};
use crate::serve::volumes::{Located, locate};
use crate::serve;
use crate::store;

/// Whether the standing may land files at the destination.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Judged {
    /// It may.
    Allowed,
    /// The grants do not reach the destination.
    Forbidden,
    /// The destination names an agent, a tool or a volume that is
    /// none.
    NoDestination,
    /// The destination's provider could not be asked.
    Error(String),
}

/// A transfer lands by `upload` over the destination agent, tool
/// or volume — the grant an upload there would take.
pub async fn judged(conn: &mut PgConnection, civilization: &Civilization, standing: &Standing, destination: &Destination) -> Result<Judged, store::Error> {
    Ok(match destination {
        Destination::Agent { agent, .. } => {
            let Some(record) = store::agents::by_reference(conn, agent, false).await? else {
                return Ok(Judged::NoDestination);
            };
            let state = serve::agents::state(civilization, record.id).await;
            if judge::agents::over(standing, agents::Over::Upload, &record, state) { Judged::Allowed } else { Judged::Forbidden }
        }
        Destination::Tool { tool, .. } => {
            let Some((tool, _)) = serve::tools::resolve(conn, civilization, tool, false).await? else {
                return Ok(Judged::NoDestination);
            };
            if serve::tools::reaches(conn, civilization, standing, tools::Over::Upload, &tool).await? {
                Judged::Allowed
            } else {
                Judged::Forbidden
            }
        }
        Destination::Volume { volume, .. } => match locate(conn, civilization, volume).await? {
            Located::Volume(listed) => {
                if judge::volumes::over(standing, volumes::Over::Upload, &listed) {
                    Judged::Allowed
                } else {
                    Judged::Forbidden
                }
            }
            Located::None => Judged::NoDestination,
            Located::Failed(error) => Judged::Error(error),
        },
    })
}
