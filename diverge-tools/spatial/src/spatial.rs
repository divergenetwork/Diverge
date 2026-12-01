//! The MCP server: the tool's state, and the five tools served.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use rmcp::model::{CallToolRequestParams, CallToolResponse, CallToolResult, Implementation, ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler};

use crate::store::Store;
use crate::tags::Daemon;
use crate::tools;

/// What every MCP session shares: the proxy's client, the database
/// pool, and the one daemon connection — all made on first use.
#[derive(Default)]
pub struct State {
    /// The proxy, from the inside.
    pub client: Client,
    /// Where everyone stands.
    pub store: Store,
    /// The daemon, for the tag.
    pub daemon: Daemon,
}

/// The server one MCP session is served by: every session the proxy
/// opens is a clone of one plane, so the state is the container's.
#[derive(Clone, Default)]
pub struct Spatial {
    state: Arc<State>,
}

impl Spatial {
    /// A plane, holding nothing yet.
    pub fn new() -> Spatial {
        Spatial::default()
    }
}

/// The instructions an agent's MCP client is handed on connecting.
const INSTRUCTIONS: &str = "A world of buildings, where an agent's place is state. \
`enter` a building by its slug and the daemon is given the tag that says you stand there; `move` to a point and you walk, into a building or out of every one; `leave` stands you in the open world. \
`nearby` answers the attendants within their reach and the agents within yours. \
`world` answers the whole plane and everyone's place: read it before you choose a building. \
Where you stand is the daemon's record, not this tool's: a tag on your agent. \
A move is a tool call, and the daemon records it.";

impl ServerHandler for Spatial {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("spatial", env!("CARGO_PKG_VERSION")))
            .with_instructions(INSTRUCTIONS)
    }

    async fn list_tools(&self, _request: Option<PaginatedRequestParams>, _context: RequestContext<RoleServer>) -> Result<ListToolsResult, ErrorData> {
        Ok(ListToolsResult::with_all_items(tools::all()))
    }

    /// Every call: the tool by name, as the caller the daemon attested.
    /// A tool's own failure is its error result, for the agent to read;
    /// only a tool the plane does not have is a protocol error.
    async fn call_tool(&self, request: CallToolRequestParams, context: RequestContext<RoleServer>) -> Result<CallToolResponse, ErrorData> {
        if !tools::NAMES.contains(&request.name.as_ref()) {
            return Err(ErrorData::invalid_params(format!("the spatial tool has no tool named {}", request.name), None));
        }
        // The `_meta` the daemon attested: rmcp hoists a request's
        // `_meta` off the params and onto the request context, which is
        // where an agent's caller is read from.
        let meta = &context.meta;
        let outcome = tools::call(&request.name, &self.state, meta, request.arguments.unwrap_or_default()).await;
        Ok(CallToolResponse::from(match outcome {
            Ok(value) => CallToolResult::structured(value),
            Err(failure) => CallToolResult::error(vec![rmcp::model::ContentBlock::text(failure.to_string())]),
        }))
    }
}
