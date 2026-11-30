//! The server: the page, the API, the registration, and an MCP server
//! with no tools.
//!
//! A steward has nothing to offer an agent: it is a person's door into
//! the same plane. The image still answers `/mcp`, because every tool
//! container's program is expected to, and it answers it empty.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Client;
use rmcp::model::{CallToolRequestParams, CallToolResponse, Implementation, ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler};

use crate::daemon::Daemon;
use crate::web;

/// What every request shares: the proxy's client and the one daemon
/// connection.
#[derive(Default)]
pub struct State {
    /// The proxy, from the inside.
    pub client: Client,
    /// The daemon, for the gathering and the speaking.
    pub daemon: Daemon,
}

/// The steward, one per container.
#[derive(Clone, Default)]
pub struct Steward {
    state: Arc<State>,
}

impl Steward {
    /// A steward, holding nothing yet.
    pub fn new() -> Steward {
        Steward::default()
    }

    /// The proxy's client.
    pub fn client(&self) -> &Client {
        &self.state.client
    }

    /// The daemon connection.
    pub fn daemon(&self) -> &Daemon {
        &self.state.daemon
    }

    /// The routes: the frontend and the API.
    pub fn routes(&self) -> axum::Router {
        web::routes(self.clone())
    }
}

impl ServerHandler for Steward {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("steward", env!("CARGO_PKG_VERSION")))
            .with_instructions("A person's page onto the plane: no tools are served to agents here.")
    }

    async fn list_tools(&self, _request: Option<PaginatedRequestParams>, _context: RequestContext<RoleServer>) -> Result<ListToolsResult, ErrorData> {
        Ok(ListToolsResult::with_all_items(Vec::new()))
    }

    async fn call_tool(&self, request: CallToolRequestParams, _context: RequestContext<RoleServer>) -> Result<CallToolResponse, ErrorData> {
        Err(ErrorData::invalid_params(format!("the steward serves no tool to agents, and has none named {}", request.name), None))
    }
}
