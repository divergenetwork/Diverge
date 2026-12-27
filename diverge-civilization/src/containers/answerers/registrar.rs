//! The container registered: its dependencies deployed.

use diverge_sdk::provider::client::Registrar;
use diverge_sdk::shared::containers::dependencies::Template;
use diverge_sdk::shared::error::Error;

use super::{Answerer, Registration};
use crate::containers::deploy;

/// The one ask a provider makes before the container's id is out, answered in order:
///
/// 1. Every dependency deployed as [`deploy`](crate::containers::deploy)
///    states, where the program declared any; the first that cannot be
///    is the run's error. A tool container declares none, and one that
///    does is refused there.
/// 2. The registration marked settled, or failed, whichever that came
///    to: what the program's own asks of the civilization were
///    waiting on — see [`Answerer::settled`].
impl Registrar for Answerer {
    async fn register(&self, _id: String, dependencies: Vec<Template>) -> Result<(), Error> {
        let deployed = match dependencies.is_empty() {
            true => Ok(()),
            false => deploy::deploy(self, dependencies).await,
        };
        // Rule 2.
        self.registration.send_replace(match deployed {
            Ok(()) => Registration::Settled,
            Err(_) => Registration::Failed,
        });
        deployed
    }
}
