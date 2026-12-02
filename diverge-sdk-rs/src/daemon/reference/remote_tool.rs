//! A standalone tool on another daemon, named once and for all.

use serde::{Deserialize, Serialize};

use super::Tool;

/// The standalone tool another daemon holds, which a connected tool
/// is held from: by its template and its index there, and no other
/// way. The rules:
///
/// 1. **Never by its name.** A name names a tool for now, and is free
///    again once that tool is deleted; what a connected tool is held
///    from is stated once and for all, so that the three that name the
///    connected tool — its daemon, this, and its index — never come to
///    name another, and a [`link`](crate::daemon::link) can always be
///    written to it.
/// 2. **One JSON object**, `{"template":…,"index":…}`: the form of
///    [`Tool`]'s once-and-for-all variant, member for member. An
///    object with any other member, `name` among them, does not
///    decode.
/// 3. **The other daemon reads it as a [`Tool`]**: the connect this
///    daemon opens there names the tool by that pair, as [`Tool`]'s
///    `From` of this makes it.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct RemoteTool {
    /// The template the tool was made from on its daemon, by id.
    pub template: String,
    /// The tool's number among all tools that daemon ever made from
    /// that template, as its list item there carries it.
    pub index: u64,
}

impl From<RemoteTool> for Tool {
    fn from(tool: RemoteTool) -> Tool {
        Tool::TemplateIndex {
            template: tool.template,
            index: tool.index,
        }
    }
}
