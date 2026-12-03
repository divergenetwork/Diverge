//! Dependency tools: one per dependency template and owner, as far as
//! its image's scope shares it, with the agents that depend on it
//! and the tool running from it.
//!
//! A dependency template is a
//! [`Template`](crate::shared::containers::dependencies::Template) an
//! agent's program declares at its registration, of a dependency
//! tool's image — lazy, run while it is used, or eager, kept while
//! any agent is attached, as the image's `mode` says, under the scope
//! the image's `scope` names — held by its id, the hash of its
//! canonical bytes, so the same template declared twice is one. A
//! DEPENDENCY TOOL is that template under one OWNER, which the
//! image's scope decides: a template of an image whose scope is
//! `instance` is one tool per agent instance, owned by that agent;
//! one whose scope is `template` is one tool, owned by nobody.
//! Nothing on this wire makes one: the first registration that
//! declares the template under that owner does, and every registration
//! RESETS what the agent depends on — exactly the tools of the
//! templates it declared then, each noting when the agent last
//! declared it, and a tool it declared before and not again is its
//! dependency no more. A tool outlives the registrations. An instance
//! tool goes with its agent's delete, its `instance` compartment with
//! it, and the agent's delete is refused while such a tool is active; no request here deletes a tool, and what removes a template's
//! every tool, the template-scoped one among them, is the delete of the
//! dependency template's
//! [compartment](crate::daemon::endpoints::postgres::compartments::delete).
//! That compartment is made by the first connection a tool of the
//! template opens to its `template` database. Where none was ever
//! opened there is no compartment, and a template-scoped tool is
//! removed as soon as no agent is attached to it: by the delete of
//! the last agent attached, or by that agent's registration declaring
//! the template no more. The agent's delete is refused while such a
//! tool is active.
//! [`get`] answers one tool by its template and its owner, as a list
//! would report it; [`list`] lists them, narrowed, each with the
//! agents that depend on it — at most one for an instance tool, every
//! agent for a template-scoped one — and the one run from it, if its container
//! is up; [`tag`] and [`untag`] change one tool's tags, which are the
//! tool's and not in the template's hash.
//!
//! # The run
//!
//! A tool has at most one run: a lazy tool's container, while
//! something holds it, and an eager tool's, while the daemon keeps it
//! up. Every tool an agent's program declares, of either scope, is
//! deployed when the agent's container starts — one that cannot be
//! fails the agent's start — and is held while that agent is being
//! started, has a message on its way or is active.
//! It is listed on the tool, by where it runs, and nowhere else —
//! never among the [`standalone_tools`](super::standalone_tools), whose
//! endpoints find no dependency tool. A tool is named by its template
//! and its owner, a
//! [`reference::Dependency`](crate::daemon::reference::Dependency),
//! for the four operations on a running container's files:
//! [`filetree`] watches one whole; [`download`] sends the client a
//! file or a directory out of it, [`upload`] puts files into it, and
//! [`transfer`] copies out of it into an agent, a tool, a dependency
//! tool or a volume, the bytes never reaching the client. Each deploys
//! a tool that is not running, and holds it up while it runs.
//! [`frontend`] sends one HTTP request to the pages its program
//! serves, and [`api`] one to the API it serves. [`logs`](super::logs) reads what the daemon kept of every
//! call and read it routed into one, running or not.
//!
//! [`memory_usage`] and [`disk_usage`] ask how much memory, and how
//! much of its own disk, one's container is using now: see
//! [`usage`](crate::daemon::usage).

pub mod api;
pub mod download;
pub mod exec;
pub mod filetree;
pub mod frontend;
pub mod get;
pub mod list;
pub mod tag;
pub mod terminal;
pub mod transfer;
pub mod untag;
pub mod upload;
pub mod memory_usage;
pub mod disk_usage;
