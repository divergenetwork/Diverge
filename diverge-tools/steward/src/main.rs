//! `steward`, as a tool container: a person's page onto a plane.
//!
//! The plane is the arguments': buildings with boxes and attendants, the
//! same shape an agent's world takes. The positions are the agents'
//! tags, read from the daemon on every request; nothing is cached here.
//!
//! Two doors, both beneath paths the image declares: `/frontend` is the
//! page a person looks at, `/api` is the same thing as JSON. Neither is
//! served to an agent — the daemon stamps the caller on every request
//! and this program refuses anything that is not a client's — because an
//! agent's side of the plane is the plane's own tools.
//!
//! `POST /register` once, then the MCP server at `/mcp`, which serves no
//! tools. `--schema` prints the JSON Schema of the arguments.

mod arguments;
mod caller;
mod daemon;
mod failure;
mod plane;
mod register;
mod steward;
mod web;

use std::io::Write as _;
use std::sync::Arc;

use rmcp::transport::streamable_http_server::session::local::LocalSessionManager;
use rmcp::transport::{StreamableHttpServerConfig, StreamableHttpService};

use crate::arguments::Arguments;
use crate::steward::Steward;

/// The program: the server, or — on `--schema` — the schema.
fn main() {
    let mut arguments = std::env::args_os().skip(1);
    match (arguments.next(), arguments.next()) {
        (None, None) => {}
        (Some(argument), None) if argument == "--schema" => return schema(),
        _ => {
            let _ = writeln!(std::io::stderr(), "usage: steward [--schema]");
            std::process::exit(2);
        }
    }
    let runtime = tokio::runtime::Builder::new_multi_thread().enable_all().build().expect("the runtime could not be built");
    runtime.block_on(serve());
}

/// `--schema`: the JSON Schema of [`Arguments`], pretty-printed.
fn schema() {
    let text = match serde_json::to_string_pretty(&schemars::schema_for!(Arguments)) {
        Ok(text) => text,
        Err(error) => {
            let _ = writeln!(std::io::stderr(), "{error}");
            std::process::exit(1);
        }
    };
    if let Err(error) = writeln!(std::io::stdout(), "{text}") {
        let _ = writeln!(std::io::stderr(), "{error}");
        std::process::exit(1);
    }
}

/// The server, for the container's life, bound on the loopback.
async fn serve() {
    let steward = Steward::new();
    let mcp = StreamableHttpService::new({
        let steward = steward.clone();
        move || Ok(steward.clone())
    }, Arc::new(LocalSessionManager::default()), StreamableHttpServerConfig::default());
    let app = steward
        .routes()
        .route("/register", axum::routing::post(register::register))
        .nest_service("/mcp", mcp);
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", diverge_sdk::container_proxy::inside::port())).await.expect("the port could not be bound");
    axum::serve(listener, app).await.expect("the server stopped unexpectedly");
}
