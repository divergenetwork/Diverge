//! The tool a create holds, as its daemon names it once and for all.

use serde::{Deserialize, Serialize};

use crate::daemon::reference;

/// The tool another daemon holds, as a create names it: by its
/// template and its index there, and no other way. The rules:
///
/// 1. **Never by its name.** A name names a tool for now, and is free
///    again once that tool is deleted; what a connected tool is held
///    from is stated once and for all, so that the three that name the
///    connected tool — its daemon, this, and its index — never come to
///    name another, and so that a [`link`](crate::daemon::link) can
///    always be written to it.
/// 2. **One JSON object**, `{"template":…,"index":…}`: the form of
///    [`reference::Tool`]'s once-and-for-all variant, member for
///    member. An object with any other member, `name` among them, does
///    not decode, and the request is malformed.
/// 3. **What is kept and listed is a [`reference::Tool`]**, as it was:
///    a connected tool held by its tool's name from before this rule
///    is kept, listed and reached as it was held.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Tool {
    /// The template the tool was made from on its daemon, by id.
    pub template: String,
    /// The tool's number among all tools that daemon ever made from
    /// that template, as its list item there carries it.
    pub index: u64,
}

impl From<Tool> for reference::Tool {
    fn from(tool: Tool) -> reference::Tool {
        reference::Tool::TemplateIndex {
            template: tool.template,
            index: tool.index,
        }
    }
}
