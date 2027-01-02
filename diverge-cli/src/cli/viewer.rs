//! The viewer's own setting, read or written by itself: its redial. Its civilizations and its
//! default civilization are [`own`](super::own)'s, as the CLI's are.

use std::path::Path;

use super::Error;
use super::setting::{read, set, write};
use crate::arguments::RedialSetting;
use crate::config::Viewer;
use crate::document::{self, Which};
use crate::lifecycle::Program;

/// `diverge viewer redial get|set`: `get` prints `never` or the
/// number of seconds; `set` takes either, and is refused while the
/// viewer runs on the root — see [`set`].
pub async fn redial(root: &Path, action: RedialSetting) -> Result<(), Error> {
    match action {
        RedialSetting::Get => {
            let redial = read::<Viewer>(root, Which::Viewer).await?.redial;
            let said = match serde_json::to_value(redial).map_err(document::Error::Json)? {
                serde_json::Value::String(word) => word,
                seconds => seconds.to_string(),
            };
            write(format!("{said}\n").into_bytes()).await
        }
        RedialSetting::Set { value } => {
            set(root, Program::Viewer, Which::Viewer, |config: &mut Viewer| {
                config.redial = value;
                Ok(())
            })
            .await
        }
    }
}
