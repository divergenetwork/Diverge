//! Standalone tools: the MCP servers the daemon runs for its agents
//! on their own record, and names.
//!
//! A tool is a tool container — an MCP server in a container, the
//! provider protocol's `containers::tools::run` — that the daemon holds
//! under a name of the caller's choosing. A [`create`] makes it from a
//! [`template`](templates) — the image, the limits and the arguments,
//! held by its hash — with the provider it is pinned to and the mounts
//! that are its own, exactly as an [`agent`](super::agents) is, and the
//! daemon runs it. A tool another daemon holds, reached over that
//! daemon's [`connect`], is no tool of this family: it is held by the
//! [`connected_standalone_tools`](super::connected_standalone_tools)
//! family, and no request here finds one. What a tool is FOR is being
//! attached to agents: an
//! [`attach_agent_instance`] puts it among the MCP servers the daemon
//! answers one agent's tool calls with, and an
//! [`attach_agent_template`] among every agent's of a template —
//! those made already and those made after — under the tool's name,
//! and the agent's merged tool list says which tool serves each entry
//! under `_meta`, its image and its key, as
//! [`shared::mcp`](crate::shared::mcp) states. A tool may be attached
//! to any number of agents and templates at once; an agent attached
//! both ways has it once; a [`detach_agent_instance`] or a
//! [`detach_agent_template`] takes it back the way it was put on.
//! Either lands on an active agent as on an idle one: the agent's
//! proxy serves the tool, or serves it no more, from that instant,
//! and tells the agent its tool list changed; a call in flight is
//! answered still.
//!
//! # One container per tool
//!
//! However many agents a tool is attached to, one tool container runs.
//! It is deployed by the first thing that uses it — the start of an
//! agent it is attached to among them, which deploys every tool the
//! agent is served and fails where one cannot be — and undeployed
//! `idle_seconds` after the last thing that held it let go. What holds
//! it: an agent it is attached to being started, having a message on
//! its way or being active; an MCP exchange in
//! flight into it; a connect scope open on it; a file tree watch, a
//! download, an upload or a transfer in progress on it; a command
//! running in it or a terminal open in it; a frontend request or an
//! API request in
//! progress; and any scope its own program has open on the daemon. An
//! attachment alone holds a lazy tool not at all, and a message for
//! an agent that is up brings back, before it is delivered, any tool
//! the agent is served that has gone down. An eager tool, its
//! image's `mode`, is held as well by the attachment itself — to any
//! agent or any template, whether or not an agent runs — and is
//! started again while attached whenever its container ends. None of
//! these makes a tool active: a tool is active only while a call or a
//! read it was asked is unanswered. A create runs nothing.
//!
//! [`templates`] holds what tools are made from; [`create`] makes a
//! tool under a name from one; [`edit`] changes what one mounts;
//! [`attach_agent_instance`] and [`detach_agent_instance`] put it on
//! one agent and take it off, [`attach_agent_template`] and
//! [`detach_agent_template`] on every agent of a template; [`delete`]
//! removes a tool that is attached nowhere;
//! [`get`] answers one as a list would; [`list`] lists them, narrowed,
//! with the agents and the templates each is attached to and its tags; [`tag`] and
//! [`untag`] change a tool's tags; [`connect`] serves a tool to
//! another daemon, and holds the tool while it is open;
//! [`filetree`] watches one's container whole; [`download`] sends the
//! client a file or a directory out of a tool's container, [`upload`]
//! puts files into it, and [`transfer`] copies out of it into an agent,
//! another tool or a volume, the bytes never reaching the client;
//! [`frontend`] sends one HTTP request to the pages its program
//! serves, and [`api`] one to the API it serves.
//! [`logs`](super::logs) reads what the daemon kept of
//! every call and read it routed into a tool. A dependency an agent declares at register time
//! is no tool of this family: the daemon deploys it then and there,
//! holds its template as a record of the
//! [`dependency_tools`](super::dependency_tools) family, and serves the
//! running tool there, under its template; no request here finds
//! one. A tool declares no dependencies.
//!
//! [`memory_usage`] and [`disk_usage`] ask how much memory, and how
//! much of its own disk, one's container is using now: see
//! [`usage`](crate::daemon::usage).

pub mod api;
pub mod attach_agent_instance;
pub mod attach_agent_template;
pub mod connect;
pub mod create;
pub mod delete;
pub mod detach_agent_instance;
pub mod detach_agent_template;
pub mod download;
pub mod edit;
pub mod exec;
pub mod filetree;
pub mod frontend;
pub mod get;
pub mod list;
pub mod tag;
pub mod templates;
pub mod terminal;
pub mod transfer;
pub mod untag;
pub mod upload;
pub mod memory_usage;
pub mod disk_usage;
