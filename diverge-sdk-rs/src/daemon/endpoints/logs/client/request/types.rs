//! Which kinds of item a logs read is narrowed to.

use serde::{Deserialize, Serialize};

use super::ItemType;

/// The kinds of item a logs read sends: those listed, or every one
/// but those listed. The rules:
///
/// 1. **One or the other, by shape.** Externally tagged, snake case:
///    `{"include":[…]}` or `{"exclude":[…]}`. An object holding both,
///    or neither, does not decode.
/// 2. **`include`** sends an item whose kind is any one of those
///    listed. An empty list sends nothing.
/// 3. **`exclude`** sends an item whose kind is none of those listed.
///    An empty list sends every item.
/// 4. **A kind is its name**, as the item's own `type` carries it: see
///    [`ItemType`]. A kind the log read does not have is listed to no
///    effect: included, it matches nothing; excluded, it rules nothing
///    out.
/// 5. **One kind alone** is `{"include":[that kind]}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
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
    /// Whether an item of the kind `name` is sent: rules 2 to 4.
    pub fn admits(&self, name: &str) -> bool {
        match self {
            Types::Include(kinds) => kinds.iter().any(|kind| kind.name() == name),
            Types::Exclude(kinds) => !kinds.iter().any(|kind| kind.name() == name),
        }
    }
}
