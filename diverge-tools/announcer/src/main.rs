//! `announcer`, as a tool container: one message, and the daemon's
//! answer.
//!
//! This image exists to show where authority sits. It declares one
//! grant at its registration — to message agents carrying the tags its
//! arguments name — and then asks the daemon to message an agent. The
//! daemon judges, and the tool carries back the word: `delivered` for
//! an agent standing inside the plane's reach, `forbidden` for one
//! that stands outside it. The program never decides; it cannot, since
//! what it may reach is fixed in the daemon's own resolution of the
//! grant.
//!
//! The program is an HTTP server on the container's loopback, at the
//! port [`diverge_sdk::container_proxy::inside::port()`] names: `POST
//! /register` once, and the MCP server at `/mcp`. `--schema` prints
//! the JSON Schema of the arguments the image takes.

mod announcer;
mod arguments;
mod daemon;
mod failure;
mod register;
mod tools;

use std::io::Write as _;
use std::sync::Arc;

use rmcp::transport::streamable_http_server::session::local::LocalSessionManager;
use rmcp::transport::{StreamableHttpServerConfig, StreamableHttpService};

use crate::announcer::Announcer;
use crate::arguments::Arguments;

/// The program: the server, or — on `--schema` — the schema.
fn main() {
    let mut arguments = std::env::args_os().skip(1);
    match (arguments.next(), arguments.next()) {
        (None, None) => {}
        (Some(argument), None) if argument == "--schema" => return schema(),
        _ => {
            let _ = writeln!(std::io::stderr(), "usage: announcer [--schema]");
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
    let announcer = Announcer::new();
    let mcp = StreamableHttpService::new(move || Ok(announcer.clone()), Arc::new(LocalSessionManager::default()), StreamableHttpServerConfig::default());
    let app = axum::Router::new()
        .route("/register", axum::routing::post(register::register))
        .nest_service("/mcp", mcp);
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", diverge_sdk::container_proxy::inside::port())).await.expect("the port could not be bound");
    axum::serve(listener, app).await.expect("the server stopped unexpectedly");
}
