//! `announce`: one message, and the daemon's answer.

use rmcp::model::MetaObject;
use schemars::JsonSchema;
use serde::Deserialize;
use serde_json::{Value, json};

use crate::daemon;
use crate::failure::Failure;
use crate::announcer::State;

/// The tool's name.
pub const NAME: &str = "announce";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "Send one message to one agent, and answer what the daemon said: `delivered` where the agent stands inside this tool's reach, `forbidden` where it does not. The reach is a tag the plane puts on an agent, declared once at this tool's registration; nothing here decides it.";

/// What `announce` takes.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {
    /// The agent to message: by its name, as its create gave it, or by
    /// its template and index.
    pub agent: diverge_sdk::daemon::reference::Agent,
    /// What to say.
    pub text: String,
}

/// Send the message, and answer the daemon's word.
pub async fn call(state: &State, _meta: &MetaObject, parameters: Parameters) -> Result<Value, Failure> {
    if parameters.text.is_empty() {
        return Err(Failure::Parameters("`text` is not empty".to_string()));
    }
    let answer = daemon::send(&state.daemon, &state.client, parameters.agent.clone(), &parameters.text).await?;
    let mut value = json!({
        "agent": parameters.agent,
        "answer": answer.word(),
    });
    if let Some(detail) = answer.detail() {
        value["detail"] = Value::String(detail);
    }
    Ok(value)
}
