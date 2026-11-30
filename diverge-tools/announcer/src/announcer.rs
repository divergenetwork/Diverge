//! The MCP server: the tool's state, and the one tool served.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use rmcp::model::{CallToolRequestParams, CallToolResponse, CallToolResult, Implementation, ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler};

use crate::daemon::Daemon;
use crate::tools;

/// What every MCP session shares: the proxy's client and the one
/// daemon connection, made on first use.
#[derive(Default)]
pub struct State {
    /// The proxy, from the inside.
    pub client: Client,
    /// The daemon, for the message.
    pub daemon: Daemon,
}

/// The server one MCP session is served by.
#[derive(Clone, Default)]
pub struct Announcer {
    state: Arc<State>,
}

impl Announcer {
    /// An announcer, holding nothing yet.
    pub fn new() -> Announcer {
        Announcer::default()
    }
}

/// The instructions an agent's MCP client is handed on connecting.
const INSTRUCTIONS: &str = "Sends one message to one agent and answers what the daemon said. \
`announce` takes the agent — by name, or by its template and index — and the text. \
The answer is `delivered` where the daemon's grant reaches that agent, `forbidden` where it does not: \
this tool may message only the agents the plane has tagged, and the daemon decides, not the tool.";

impl ServerHandler for Announcer {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("announcer", env!("CARGO_PKG_VERSION")))
            .with_instructions(INSTRUCTIONS)
    }

    async fn list_tools(&self, _request: Option<PaginatedRequestParams>, _context: RequestContext<RoleServer>) -> Result<ListToolsResult, ErrorData> {
        Ok(ListToolsResult::with_all_items(tools::all()))
    }

    async fn call_tool(&self, request: CallToolRequestParams, context: RequestContext<RoleServer>) -> Result<CallToolResponse, ErrorData> {
        if !tools::NAMES.contains(&request.name.as_ref()) {
            return Err(ErrorData::invalid_params(format!("the announcer has no tool named {}", request.name), None));
        }
        let meta = &context.meta;
        let outcome = tools::call(&request.name, &self.state, meta, request.arguments.unwrap_or_default()).await;
        Ok(CallToolResponse::from(match outcome {
            Ok(value) => CallToolResult::structured(value),
            Err(failure) => CallToolResult::error(vec![rmcp::model::ContentBlock::text(failure.to_string())]),
        }))
    }
}
