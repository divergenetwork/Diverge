//! The viewer's settings themselves.

use diverge_sdk::wire::proxy::Redial;
use indexmap::IndexMap;
use serde::{Deserialize, Serialize};

use super::Civilization;

/// The name the built-in default civilization has, as the CLI's has.
pub const LOCAL: &str = "local";

/// The file under the root a running viewer holds locked for its
/// life, with its process id inside: one viewer per root, and what
/// the CLI probes before it writes a setting, starts or stops one.
pub const LOCK_FILE: &str = "viewer.lock";

/// Everything the app is told: the civilizations it may dial, by name, as
/// the CLI keeps its own; which of them is dialled when the start
/// names none; and how a civilization is dialled again.
///
/// Nothing set is this type's [`Default`]. An unknown key is an
/// error, so a misspelled setting is refused rather than ignored.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields, default)]
pub struct Config {
    /// Whether the app dials the civilization again by itself when the
    /// connection ends or a dial fails, and how long it waits first:
    /// `never`, or a whole number of seconds, at least `1`. Absent,
    /// every 5 seconds, as the civilization redials a provider — see
    /// [`Redial`].
    #[serde(skip_serializing_if = "Redial::is_default")]
    pub redial: Redial,
    /// The civilization dialled when the start names none, by its name in
    /// `civilizations`.
    pub default: String,
    /// The civilizations the app may dial, by name, in the order they were
    /// added.
    pub civilizations: IndexMap<String, Civilization>,
}

/// The built-in default: a redial of five seconds, and one civilization, [`LOCAL`] — the civilization on this
/// host at a civilization's own default port, which is the CLI's default
/// civilization too — with no account. An account is an identity somebody
/// signed in, and none can be supposed: the app does not start until
/// the civilization it is to dial has one.
impl Default for Config {
    fn default() -> Self {
        let local = Civilization {
            address: format!("ws://127.0.0.1:{}/", diverge_sdk::civilization::DEFAULT_PORT),
            default: None,
            identity: None,
            accounts: IndexMap::new(),
        };
        Config {
            redial: Redial::default(),
            default: LOCAL.to_string(),
            civilizations: IndexMap::from([(LOCAL.to_string(), local)]),
        }
    }
}
