//! Which kinds of item a logs read is narrowed to.

use serde::{Deserialize, Deserializer, Serialize};

use super::ItemType;

/// The kinds of item a logs read sends: those listed, or every one
/// but those listed. In a request these are the request's own
/// members, `include` and `exclude`, and not an object beneath one.
/// The rules:
///
/// 1. **One or the other.** Externally tagged, snake case: the member
///    `include`, or the member `exclude`, each a list of kinds.
/// 2. **`include`** sends an item whose kind is any one of those
///    listed. An empty list sends nothing.
/// 3. **`exclude`** sends an item whose kind is none of those listed.
///    An empty list sends every item.
/// 4. **Neither** is no narrowing: every kind is sent, as if every
///    kind were included and none excluded. A request holds that as
///    no `Types` at all.
/// 5. **Both does not decode.** A request holding `include` and
///    `exclude` together is malformed. It is never read as one of the
///    two.
/// 6. **A member that is no list of kinds does not decode.** It is
///    never read as absent.
/// 7. **A kind is its name**, as the item's own `type` carries it: see
///    [`ItemType`]. A kind the log read does not have is listed to no
///    effect: included, it matches nothing; excluded, it rules nothing
///    out.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize)]
#[derive(schemars::JsonSchema)]
#[schemars(rename = "LogsTypes")]
#[serde(rename_all = "snake_case")]
pub enum Types {
    /// Only these kinds: rule 2.
    Include(Vec<ItemType>),
    /// Every kind but these: rule 3.
    Exclude(Vec<ItemType>),
}

impl Types {
    /// Whether an item of the kind `name` is sent: rules 2, 3 and 7.
    pub fn admits(&self, name: &str) -> bool {
        match self {
            Types::Include(kinds) => kinds.iter().any(|kind| kind.name() == name),
            Types::Exclude(kinds) => !kinds.iter().any(|kind| kind.name() == name),
        }
    }
}

/// The two members as they are written, each there or not.
#[derive(Deserialize)]
struct Written {
    #[serde(default)]
    include: Option<Vec<ItemType>>,
    #[serde(default)]
    exclude: Option<Vec<ItemType>>,
}

/// The narrowing read out of the members of the object it is flattened
/// into: rules 4 to 6.
///
/// This is written out, and serde's own reading of a flattened
/// optional enum not used, because that reading takes whichever of the
/// two members comes first and passes over the other, and reads a
/// member it cannot decode as absent.
pub fn flat<'de, D: Deserializer<'de>>(deserializer: D) -> Result<Option<Types>, D::Error> {
    let written = Written::deserialize(deserializer)?;
    match (written.include, written.exclude) {
        // Rule 4.
        (None, None) => Ok(None),
        (Some(kinds), None) => Ok(Some(Types::Include(kinds))),
        (None, Some(kinds)) => Ok(Some(Types::Exclude(kinds))),
        // Rule 5.
        (Some(_), Some(_)) => Err(serde::de::Error::custom("`include` and `exclude` are not given together")),
    }
}
