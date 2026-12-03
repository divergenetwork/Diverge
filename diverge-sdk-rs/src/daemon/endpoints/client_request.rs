//! Every request a client can open a scope with.

use std::convert::Infallible;
use std::fmt;

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

use super::{accounts, agents, connected_standalone_tools, daemons, dependency_tools, events, identities, images, info, logs, postgres, providers, requests, roles, standalone_tools, volumes};

/// The payload of a
/// [`Request`](crate::wire::frame::client::ClientFrame::Request).
///
/// One variant per scope, in tag order, plus
/// [`Invalid`](Self::Invalid). This is the only place the tag values
/// meet: each request states its own in its own module, and nothing
/// else can see all of them at once — so this is what the table in
/// [`endpoints`](super) is a table OF.
///
/// # Decoding cannot fail
///
/// There is no error type. A payload this does not understand — an
/// unknown tag, a body that will not parse, no bytes at all — becomes
/// [`Invalid`](Self::Invalid) rather than a failure, so the daemon
/// always has a request to answer and a malformed one is a scope like
/// any other. The alternative, refusing to decode, would leave the
/// daemon holding bytes it could not name and no scope to complain in.
#[derive(Debug, Clone, PartialEq)]
pub enum ClientRequest<'a> {
    /// Tag `0`. Create an agent under a name.
    AgentsCreate(agents::create::client::request::Frame),
    /// Tag `1`. Get one agent.
    AgentsGet(agents::get::client::request::Frame),
    /// Tag `2`. Delete an agent.
    AgentsDelete(agents::delete::client::request::Frame),
    /// Tag `3`. Ask an agent something: a chat message, or a
    /// structured decision.
    AgentsMessage(agents::message::client::request::Frame),
    /// Tag `5`. List the caller's agents, narrowed, and keep the list.
    AgentsList(agents::list::client::request::Frame),
    /// Tag `6`. Change an agent.
    AgentsEdit(agents::edit::client::request::Frame),
    /// Tag `7`. Put tags on an agent.
    AgentsTag(agents::tag::client::request::Frame),
    /// Tag `8`. Take tags off an agent.
    AgentsUntag(agents::untag::client::request::Frame),
    /// Tag `9`. Make a template.
    AgentsTemplatesCreate(agents::templates::create::client::request::Frame),
    /// Tag `10`. Get one template by id.
    AgentsTemplatesGet(agents::templates::get::client::request::Frame),
    /// Tag `11`. List the caller's templates, narrowed, and keep the list.
    AgentsTemplatesList(agents::templates::list::client::request::Frame),
    /// Tag `12`. Delete a template by id.
    AgentsTemplatesDelete(agents::templates::delete::client::request::Frame),
    /// Tag `13`. Put tags on a template.
    AgentsTemplatesTag(agents::templates::tag::client::request::Frame),
    /// Tag `14`. Take tags off a template.
    AgentsTemplatesUntag(agents::templates::untag::client::request::Frame),
    /// Tag `15`. Create a tool under a name.
    StandaloneToolsCreate(standalone_tools::create::client::request::Frame),
    /// Tag `16`. Get one tool.
    StandaloneToolsGet(standalone_tools::get::client::request::Frame),
    /// Tag `17`. Change a tool.
    StandaloneToolsEdit(standalone_tools::edit::client::request::Frame),
    /// Tag `19`. Attach a tool to one agent.
    StandaloneToolsAttachAgentInstance(standalone_tools::attach_agent_instance::client::request::Frame),
    /// Tag `20`. Detach a tool from one agent.
    StandaloneToolsDetachAgentInstance(standalone_tools::detach_agent_instance::client::request::Frame),
    /// Tag `21`. Delete a tool.
    StandaloneToolsDelete(standalone_tools::delete::client::request::Frame),
    /// Tag `22`. List the caller's tools, narrowed, and keep the list.
    StandaloneToolsList(standalone_tools::list::client::request::Frame),
    /// Tag `23`. Put tags on a tool.
    StandaloneToolsTag(standalone_tools::tag::client::request::Frame),
    /// Tag `24`. Take tags off a tool.
    StandaloneToolsUntag(standalone_tools::untag::client::request::Frame),
    /// Tag `25`. Make a tool template.
    StandaloneToolsTemplatesCreate(standalone_tools::templates::create::client::request::Frame),
    /// Tag `26`. Get one tool template by id.
    StandaloneToolsTemplatesGet(standalone_tools::templates::get::client::request::Frame),
    /// Tag `27`. List the caller's tool templates, narrowed, and keep the list.
    StandaloneToolsTemplatesList(standalone_tools::templates::list::client::request::Frame),
    /// Tag `28`. Delete a tool template by id.
    StandaloneToolsTemplatesDelete(standalone_tools::templates::delete::client::request::Frame),
    /// Tag `29`. Put tags on a tool template.
    StandaloneToolsTemplatesTag(standalone_tools::templates::tag::client::request::Frame),
    /// Tag `30`. Take tags off a tool template.
    StandaloneToolsTemplatesUntag(standalone_tools::templates::untag::client::request::Frame),
    /// Tag `32`. Get one provider.
    ProvidersGet(providers::get::client::request::Frame),
    /// Tag `33`. List the providers, narrowed.
    ProvidersList(providers::list::client::request::Frame),
    /// Tag `45`. Create an account.
    AccountsCreate(accounts::create::client::request::Frame),
    /// Tag `46`. Get one account.
    AccountsGet(accounts::get::client::request::Frame),
    /// Tag `47`. List the accounts, narrowed, and keep the list.
    AccountsList(accounts::list::client::request::Frame),
    /// Tag `48`. Delete an account.
    AccountsDelete(accounts::delete::client::request::Frame),
    /// Tag `49`. Change an account.
    AccountsEdit(accounts::edit::client::request::Frame),
    /// Tag `50`. Put tags on an account.
    AccountsTag(accounts::tag::client::request::Frame),
    /// Tag `51`. Take tags off an account.
    AccountsUntag(accounts::untag::client::request::Frame),
    /// Tag `52`. Create a role.
    RolesCreate(roles::create::client::request::Frame),
    /// Tag `53`. Get one role.
    RolesGet(roles::get::client::request::Frame),
    /// Tag `54`. List the roles, narrowed, and keep the list.
    RolesList(roles::list::client::request::Frame),
    /// Tag `55`. Delete a role.
    RolesDelete(roles::delete::client::request::Frame),
    /// Tag `56`. Change a role.
    RolesEdit(roles::edit::client::request::Frame),
    /// Tag `57`. Put tags on a role.
    RolesTag(roles::tag::client::request::Frame),
    /// Tag `58`. Take tags off a role.
    RolesUntag(roles::untag::client::request::Frame),
    /// Tag `59`. Send the client files out of an agent's container.
    AgentsDownload(agents::download::client::request::Frame),
    /// Tag `60`. Put files into an agent's container.
    AgentsUpload(agents::upload::client::request::Frame),
    /// Tag `61`. Copy files out of an agent's container elsewhere.
    AgentsTransfer(agents::transfer::client::request::Frame),
    /// Tag `62`. Send the client files out of a tool's container.
    StandaloneToolsDownload(standalone_tools::download::client::request::Frame),
    /// Tag `63`. Put files into a tool's container.
    StandaloneToolsUpload(standalone_tools::upload::client::request::Frame),
    /// Tag `64`. Copy files out of a tool's container elsewhere.
    StandaloneToolsTransfer(standalone_tools::transfer::client::request::Frame),
    /// Tag `65`. Create a volume on a provider.
    VolumesCreate(volumes::create::client::request::Frame),
    /// Tag `66`. Get one volume.
    VolumesGet(volumes::get::client::request::Frame),
    /// Tag `67`. List the volumes, narrowed.
    VolumesList(volumes::list::client::request::Frame),
    /// Tag `68`. Delete a volume.
    VolumesDelete(volumes::delete::client::request::Frame),
    /// Tag `69`. Change a volume's size or mode.
    VolumesEdit(volumes::edit::client::request::Frame),
    /// Tag `70`. Put tags on a volume.
    VolumesTag(volumes::tag::client::request::Frame),
    /// Tag `71`. Take tags off a volume.
    VolumesUntag(volumes::untag::client::request::Frame),
    /// Tag `72`. Walk a volume for its use and its hash.
    VolumesStat(volumes::stat::client::request::Frame),
    /// Tag `73`. Send the client files out of a volume.
    VolumesDownload(volumes::download::client::request::Frame),
    /// Tag `74`. Put files into a volume.
    VolumesUpload(volumes::upload::client::request::Frame),
    /// Tag `75`. Copy files out of a volume elsewhere.
    VolumesTransfer(volumes::transfer::client::request::Frame),
    /// Tag `76`. Watch an agent's container whole.
    AgentsFiletree(agents::filetree::client::request::Frame),
    /// Tag `77`. Watch a tool's container whole.
    StandaloneToolsFiletree(standalone_tools::filetree::client::request::Frame),
    /// Tag `78`. See a volume's tree, once.
    VolumesFiletree(volumes::filetree::client::request::Frame),
    /// Tag `79`. Read which database the daemon serves.
    PostgresGet(postgres::get::client::request::Frame),
    /// Tag `80`. List the container connections open through the database.
    PostgresList(postgres::list::client::request::Frame),
    /// Tag `81`. Serve a tool to another daemon.
    StandaloneToolsConnect(standalone_tools::connect::client::request::Frame),
    /// Tag `83`. Get one daemon.
    DaemonsGet(daemons::get::client::request::Frame),
    /// Tag `84`. List the remote daemons, narrowed.
    DaemonsList(daemons::list::client::request::Frame),
    /// Tag `89`. List the caller's dependency templates, narrowed.
    DependencyToolsList(dependency_tools::list::client::request::Frame),
    /// Tag `90`. Get one dependency template.
    DependencyToolsGet(dependency_tools::get::client::request::Frame),
    /// Tag `92`. Put tags on a dependency template.
    DependencyToolsTag(dependency_tools::tag::client::request::Frame),
    /// Tag `93`. Take tags off a dependency template.
    DependencyToolsUntag(dependency_tools::untag::client::request::Frame),
    /// Tag `94`. Watch a running dependency tool's container whole.
    DependencyToolsFiletree(dependency_tools::filetree::client::request::Frame),
    /// Tag `95`. Download out of a running dependency tool's
    /// container.
    DependencyToolsDownload(dependency_tools::download::client::request::Frame),
    /// Tag `96`. Upload into a running dependency tool's container.
    DependencyToolsUpload(dependency_tools::upload::client::request::Frame),
    /// Tag `97`. Transfer out of a running dependency tool's
    /// container.
    DependencyToolsTransfer(dependency_tools::transfer::client::request::Frame),
    /// Tag `101`. Attach a tool to every agent of a template.
    StandaloneToolsAttachAgentTemplate(standalone_tools::attach_agent_template::client::request::Frame),
    /// Tag `102`. Detach a tool from every agent of a template.
    StandaloneToolsDetachAgentTemplate(standalone_tools::detach_agent_template::client::request::Frame),
    /// Something this version cannot read, kept as it arrived.
    ///
    /// Tag `109`. List the events, narrowed, and keep the list.
    EventsList(events::list::client::request::Frame),
    /// Tag `111`. Say what the daemon is: its version.
    Info(info::client::request::Frame),
    /// Tag `114`. Read an agent's or a tool's log, and perhaps watch it.
    Logs(logs::client::request::Frame),
    /// Tag `115`. Run one command in an agent's container, its output streamed.
    AgentsExec(agents::exec::client::request::Frame),
    /// Tag `116`. Run one command in a standalone tool's container, its output streamed.
    StandaloneToolsExec(standalone_tools::exec::client::request::Frame),
    /// Tag `117`. Run one command in a dependency tool's container, its output streamed.
    DependencyToolsExec(dependency_tools::exec::client::request::Frame),
    /// Tag `118`. An interactive shell in an agent's container, on a terminal.
    AgentsTerminal(agents::terminal::client::request::Frame),
    /// Tag `119`. An interactive shell in a standalone tool's container, on a terminal.
    StandaloneToolsTerminal(standalone_tools::terminal::client::request::Frame),
    /// Tag `120`. An interactive shell in a dependency tool's container, on a terminal.
    DependencyToolsTerminal(dependency_tools::terminal::client::request::Frame),
    /// Tag `121`. One HTTP request to a standalone tool's frontend.
    StandaloneToolsFrontend(standalone_tools::frontend::client::request::Frame),
    /// Tag `122`. One HTTP request to a dependency tool's frontend.
    DependencyToolsFrontend(dependency_tools::frontend::client::request::Frame),
    /// Tag `124`. MCP exchanges as an agent's own.
    AgentsConnect(agents::connect::client::request::Frame),
    /// Tag `125`. Every identity announced on the connected
    /// providers, kept.
    ProvidersDaemonsList(providers::daemons::list::client::request::Frame),
    /// Tag `126`. The host's identities, each with its tags.
    IdentitiesList(identities::list::client::request::Frame),
    /// Tag `127`. Tags put on one of the host's identities.
    IdentitiesTag(identities::tag::client::request::Frame),
    /// Tag `128`. An identity signed in on the daemon's host.
    IdentitiesLogin(identities::login::client::request::Frame),
    /// Tag `129`. Tags taken off one of the host's identities.
    IdentitiesUntag(identities::untag::client::request::Frame),
    /// Tag `130`. A remote daemon recorded.
    DaemonsAdd(daemons::add::client::request::Frame),
    /// Tag `131`. A remote daemon's record changed.
    DaemonsEdit(daemons::edit::client::request::Frame),
    /// Tag `132`. A remote daemon's record deleted.
    DaemonsDelete(daemons::delete::client::request::Frame),
    /// Tag `133`. Tags put on a remote daemon's record.
    DaemonsTag(daemons::tag::client::request::Frame),
    /// Tag `134`. Tags taken off a remote daemon's record.
    DaemonsUntag(daemons::untag::client::request::Frame),
    /// Tag `135`. Every connection a client has as an account closed.
    AccountsDisconnect(accounts::disconnect::client::request::Frame),
    /// Tag `136`. A provider's record kept, and an outgoing one dialled.
    ProvidersAdd(providers::add::client::request::Frame),
    /// Tag `137`. A provider's record changed.
    ProvidersEdit(providers::edit::client::request::Frame),
    /// Tag `138`. A disabled provider's record forgotten.
    ProvidersDelete(providers::delete::client::request::Frame),
    /// Tag `139`. A provider worked with again.
    ProvidersEnable(providers::enable::client::request::Frame),
    /// Tag `140`. A provider no longer worked with, its runs taken down.
    ProvidersDisable(providers::disable::client::request::Frame),
    /// Tag `141`. Tags put on a provider's record.
    ProvidersTag(providers::tag::client::request::Frame),
    /// Tag `142`. Tags taken off a provider's record.
    ProvidersUntag(providers::untag::client::request::Frame),
    /// Tag `143`. The messages sent to the daemon, as they come.
    ProvidersDaemonsListen(providers::daemons::listen::client::request::Frame),
    /// Tag `144`. One direct message, through a provider the daemon chooses.
    ProvidersDaemonsMessage(providers::daemons::message::client::request::Frame),
    /// Tag `145`. Whether the daemon can supply an image, and its parts.
    ImagesRead(images::read::client::request::Frame),
    /// Tag `157`. Build an image on a provider, from a Containerfile.
    ImagesBuild(images::build::client::request::Frame),
    /// Tag `158`. Serve a volume over FUSE, through the daemon.
    VolumesFuseServe(volumes::fuse_serve::client::request::Frame),
    /// Tag `159`. List the images in the daemon's Stores.
    ImagesList(images::list::client::request::Frame),
    /// Tag `160`. Push an image into the daemon's Store on a provider.
    ImagesPush(images::push::client::request::Frame),
    /// Tag `161`. Get one of the host's identities, with its tags.
    IdentitiesGet(identities::get::client::request::Frame),
    /// Tag `162`. Get one image in a Store of the daemon's.
    ImagesGet(images::get::client::request::Frame),
    /// Tag `163`. Delete an image in a Store of the daemon's, or some
    /// of its platforms.
    ImagesDelete(images::delete::client::request::Frame),
    /// Tag `164`. Publish one or more images to a registry as one
    /// image.
    ImagesPublish(images::publish::client::request::Frame),
    /// Tag `165`. Hear the requests made of the caller, and answer
    /// them.
    RequestsListen(requests::listen::client::request::Frame),
    /// Tag `166`. Make a request of others, and wait for its answer.
    RequestsCreate(requests::create::client::request::Frame),
    /// Tag `167`. Make one image of one or more, in the daemon's Store
    /// on a provider.
    ImagesMerge(images::merge::client::request::Frame),
    /// Tag `146`. Hold another daemon's standalone tool under a name.
    ConnectedStandaloneToolsCreate(connected_standalone_tools::create::client::request::Frame),
    /// Tag `147`. Get one connected tool.
    ConnectedStandaloneToolsGet(connected_standalone_tools::get::client::request::Frame),
    /// Tag `148`. List the caller's connected tools, narrowed, and keep the list.
    ConnectedStandaloneToolsList(connected_standalone_tools::list::client::request::Frame),
    /// Tag `149`. Change a connected tool's name.
    ConnectedStandaloneToolsEdit(connected_standalone_tools::edit::client::request::Frame),
    /// Tag `150`. Delete a connected tool.
    ConnectedStandaloneToolsDelete(connected_standalone_tools::delete::client::request::Frame),
    /// Tag `151`. Put tags on a connected tool.
    ConnectedStandaloneToolsTag(connected_standalone_tools::tag::client::request::Frame),
    /// Tag `152`. Take tags off a connected tool.
    ConnectedStandaloneToolsUntag(connected_standalone_tools::untag::client::request::Frame),
    /// Tag `153`. Attach a connected tool to one agent.
    ConnectedStandaloneToolsAttachAgentInstance(connected_standalone_tools::attach_agent_instance::client::request::Frame),
    /// Tag `154`. Detach a connected tool from one agent.
    ConnectedStandaloneToolsDetachAgentInstance(connected_standalone_tools::detach_agent_instance::client::request::Frame),
    /// Tag `155`. Attach a connected tool to every agent of a template.
    ConnectedStandaloneToolsAttachAgentTemplate(connected_standalone_tools::attach_agent_template::client::request::Frame),
    /// Tag `156`. Detach a connected tool from every agent of a template.
    ConnectedStandaloneToolsDetachAgentTemplate(connected_standalone_tools::detach_agent_template::client::request::Frame),
    /// Tag `168`. List the database's compartments, narrowed.
    PostgresCompartmentsList(postgres::compartments::list::client::request::Frame),
    /// Tag `169`. Get one compartment.
    PostgresCompartmentsGet(postgres::compartments::get::client::request::Frame),
    /// Tag `170`. Put tags on a compartment.
    PostgresCompartmentsTag(postgres::compartments::tag::client::request::Frame),
    /// Tag `171`. Take tags off a compartment.
    PostgresCompartmentsUntag(postgres::compartments::untag::client::request::Frame),
    /// Tag `172`. Delete a compartment.
    PostgresCompartmentsDelete(postgres::compartments::delete::client::request::Frame),
    /// Tag `175`. Make a compartment before any connection has.
    PostgresCompartmentsCreate(postgres::compartments::create::client::request::Frame),
    /// Tag `176`. One Postgres connection into a compartment.
    PostgresCompartmentsConnect(postgres::compartments::connect::client::request::Frame),
    /// Tag `177`. How much memory an agent's container is using.
    AgentsMemoryUsage(agents::memory_usage::client::request::Frame),
    /// Tag `178`. How much of its own disk an agent's container is using.
    AgentsDiskUsage(agents::disk_usage::client::request::Frame),
    /// Tag `179`. How much memory a standalone tool's container is using.
    StandaloneToolsMemoryUsage(standalone_tools::memory_usage::client::request::Frame),
    /// Tag `180`. How much of its own disk a standalone tool's container is using.
    StandaloneToolsDiskUsage(standalone_tools::disk_usage::client::request::Frame),
    /// Tag `181`. How much memory a dependency tool's container is using.
    DependencyToolsMemoryUsage(dependency_tools::memory_usage::client::request::Frame),
    /// Tag `182`. How much of its own disk a dependency tool's container is using.
    DependencyToolsDiskUsage(dependency_tools::disk_usage::client::request::Frame),
    /// Tag `183`. How much memory a connected standalone tool's container is using.
    ConnectedStandaloneToolsMemoryUsage(connected_standalone_tools::memory_usage::client::request::Frame),
    /// Tag `184`. How much of its own disk a connected standalone tool's container is using.
    ConnectedStandaloneToolsDiskUsage(connected_standalone_tools::disk_usage::client::request::Frame),
    /// Tag `173`. One HTTP request to a standalone tool's API.
    StandaloneToolsApi(standalone_tools::api::client::request::Frame),
    /// Tag `174`. One HTTP request to a dependency tool's API.
    DependencyToolsApi(dependency_tools::api::client::request::Frame),
    /// No tag of its own. It is not a request a client sends — it is
    /// what a request BECOMES when the daemon cannot make one of the
    /// others out of it, so it carries the payload verbatim and
    /// encodes back to exactly those bytes. The daemon finishes the
    /// scope over it with nothing in front: a finish that no response
    /// precedes is already what the wire means by a request that
    /// could not be served, and it names no endpoint's error
    /// vocabulary, which an invalid request has none of.
    Invalid(&'a [u8]),
}

impl Encode for ClientRequest<'_> {
    /// The ordinary JSON failure: every request is JSON after its
    /// tag.
    type Error = serde_json::Error;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), serde_json::Error> {
        match self {
            ClientRequest::AgentsCreate(frame) => frame.encode(out),
            ClientRequest::AgentsGet(frame) => frame.encode(out),
            ClientRequest::AgentsDelete(frame) => frame.encode(out),
            ClientRequest::AgentsMessage(frame) => frame.encode(out),
            ClientRequest::AgentsList(frame) => frame.encode(out),
            ClientRequest::AgentsEdit(frame) => frame.encode(out),
            ClientRequest::AgentsTag(frame) => frame.encode(out),
            ClientRequest::AgentsUntag(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesCreate(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesGet(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesList(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesDelete(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesTag(frame) => frame.encode(out),
            ClientRequest::AgentsTemplatesUntag(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsCreate(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsGet(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsEdit(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsAttachAgentInstance(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsDetachAgentInstance(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsDelete(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsList(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTag(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsUntag(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesCreate(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesGet(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesList(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesDelete(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesTag(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTemplatesUntag(frame) => frame.encode(out),
            ClientRequest::ProvidersGet(frame) => frame.encode(out),
            ClientRequest::ProvidersList(frame) => frame.encode(out),
            ClientRequest::AccountsCreate(frame) => frame.encode(out),
            ClientRequest::AccountsGet(frame) => frame.encode(out),
            ClientRequest::AccountsList(frame) => frame.encode(out),
            ClientRequest::AccountsDelete(frame) => frame.encode(out),
            ClientRequest::AccountsEdit(frame) => frame.encode(out),
            ClientRequest::AccountsTag(frame) => frame.encode(out),
            ClientRequest::AccountsUntag(frame) => frame.encode(out),
            ClientRequest::RolesCreate(frame) => frame.encode(out),
            ClientRequest::RolesGet(frame) => frame.encode(out),
            ClientRequest::RolesList(frame) => frame.encode(out),
            ClientRequest::RolesDelete(frame) => frame.encode(out),
            ClientRequest::RolesEdit(frame) => frame.encode(out),
            ClientRequest::RolesTag(frame) => frame.encode(out),
            ClientRequest::RolesUntag(frame) => frame.encode(out),
            ClientRequest::AgentsDownload(frame) => frame.encode(out),
            ClientRequest::AgentsUpload(frame) => frame.encode(out),
            ClientRequest::AgentsTransfer(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsDownload(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsUpload(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTransfer(frame) => frame.encode(out),
            ClientRequest::VolumesCreate(frame) => frame.encode(out),
            ClientRequest::VolumesGet(frame) => frame.encode(out),
            ClientRequest::VolumesList(frame) => frame.encode(out),
            ClientRequest::VolumesDelete(frame) => frame.encode(out),
            ClientRequest::VolumesEdit(frame) => frame.encode(out),
            ClientRequest::VolumesTag(frame) => frame.encode(out),
            ClientRequest::VolumesUntag(frame) => frame.encode(out),
            ClientRequest::VolumesStat(frame) => frame.encode(out),
            ClientRequest::VolumesDownload(frame) => frame.encode(out),
            ClientRequest::VolumesUpload(frame) => frame.encode(out),
            ClientRequest::VolumesTransfer(frame) => frame.encode(out),
            ClientRequest::AgentsFiletree(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsFiletree(frame) => frame.encode(out),
            ClientRequest::VolumesFiletree(frame) => frame.encode(out),
            ClientRequest::PostgresGet(frame) => frame.encode(out),
            ClientRequest::PostgresList(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsConnect(frame) => frame.encode(out),
            ClientRequest::DaemonsGet(frame) => frame.encode(out),
            ClientRequest::DaemonsList(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsAttachAgentTemplate(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsDetachAgentTemplate(frame) => frame.encode(out),
            ClientRequest::DependencyToolsList(frame) => frame.encode(out),
            ClientRequest::DependencyToolsGet(frame) => frame.encode(out),
            ClientRequest::DependencyToolsTag(frame) => frame.encode(out),
            ClientRequest::DependencyToolsUntag(frame) => frame.encode(out),
            ClientRequest::DependencyToolsFiletree(frame) => frame.encode(out),
            ClientRequest::DependencyToolsDownload(frame) => frame.encode(out),
            ClientRequest::DependencyToolsUpload(frame) => frame.encode(out),
            ClientRequest::DependencyToolsTransfer(frame) => frame.encode(out),
            ClientRequest::EventsList(frame) => frame.encode(out),
            ClientRequest::Info(frame) => frame.encode(out),
            ClientRequest::Logs(frame) => frame.encode(out),
            ClientRequest::AgentsExec(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsExec(frame) => frame.encode(out),
            ClientRequest::DependencyToolsExec(frame) => frame.encode(out),
            ClientRequest::AgentsTerminal(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsTerminal(frame) => frame.encode(out),
            ClientRequest::DependencyToolsTerminal(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsFrontend(frame) => frame.encode(out),
            ClientRequest::DependencyToolsFrontend(frame) => frame.encode(out),
            ClientRequest::AgentsConnect(frame) => frame.encode(out),
            ClientRequest::ProvidersDaemonsList(frame) => frame.encode(out),
            ClientRequest::IdentitiesList(frame) => frame.encode(out),
            ClientRequest::IdentitiesTag(frame) => frame.encode(out),
            ClientRequest::IdentitiesUntag(frame) => frame.encode(out),
            ClientRequest::DaemonsAdd(frame) => frame.encode(out),
            ClientRequest::DaemonsEdit(frame) => frame.encode(out),
            ClientRequest::DaemonsDelete(frame) => frame.encode(out),
            ClientRequest::DaemonsTag(frame) => frame.encode(out),
            ClientRequest::DaemonsUntag(frame) => frame.encode(out),
            ClientRequest::AccountsDisconnect(frame) => frame.encode(out),
            ClientRequest::ProvidersAdd(frame) => frame.encode(out),
            ClientRequest::ProvidersEdit(frame) => frame.encode(out),
            ClientRequest::ProvidersDelete(frame) => frame.encode(out),
            ClientRequest::ProvidersEnable(frame) => frame.encode(out),
            ClientRequest::ProvidersDisable(frame) => frame.encode(out),
            ClientRequest::ProvidersTag(frame) => frame.encode(out),
            ClientRequest::ProvidersUntag(frame) => frame.encode(out),
            ClientRequest::ProvidersDaemonsListen(frame) => frame.encode(out),
            ClientRequest::ProvidersDaemonsMessage(frame) => frame.encode(out),
            ClientRequest::ImagesRead(frame) => frame.encode(out),
            ClientRequest::ImagesBuild(frame) => frame.encode(out),
            ClientRequest::VolumesFuseServe(frame) => frame.encode(out),
            ClientRequest::ImagesList(frame) => frame.encode(out),
            ClientRequest::ImagesPush(frame) => frame.encode(out),
            ClientRequest::IdentitiesGet(frame) => frame.encode(out),
            ClientRequest::ImagesGet(frame) => frame.encode(out),
            ClientRequest::ImagesDelete(frame) => frame.encode(out),
            ClientRequest::ImagesPublish(frame) => frame.encode(out),
            ClientRequest::RequestsListen(frame) => frame.encode(out),
            ClientRequest::RequestsCreate(frame) => frame.encode(out),
            ClientRequest::ImagesMerge(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsCreate(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsGet(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsList(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsEdit(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsDelete(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsTag(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsUntag(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsAttachAgentInstance(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsDetachAgentInstance(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsAttachAgentTemplate(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsDetachAgentTemplate(frame) => frame.encode(out),
            ClientRequest::IdentitiesLogin(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsList(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsGet(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsTag(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsUntag(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsDelete(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsCreate(frame) => frame.encode(out),
            ClientRequest::PostgresCompartmentsConnect(frame) => frame.encode(out),
            ClientRequest::AgentsMemoryUsage(frame) => frame.encode(out),
            ClientRequest::AgentsDiskUsage(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsMemoryUsage(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsDiskUsage(frame) => frame.encode(out),
            ClientRequest::DependencyToolsMemoryUsage(frame) => frame.encode(out),
            ClientRequest::DependencyToolsDiskUsage(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsMemoryUsage(frame) => frame.encode(out),
            ClientRequest::ConnectedStandaloneToolsDiskUsage(frame) => frame.encode(out),
            ClientRequest::StandaloneToolsApi(frame) => frame.encode(out),
            ClientRequest::DependencyToolsApi(frame) => frame.encode(out),
            ClientRequest::Invalid(bytes) => {
                out.extend_from_slice(bytes);
                Ok(())
            }
        }
    }
}

/// Dispatch on the tag, and fall back to
/// [`Invalid`](ClientRequest::Invalid) rather than refusing.
///
/// Each request is handed the WHOLE payload, tag included, because
/// each checks its own tag — this reads the byte to choose a decoder
/// and does not strip it.
impl<'a> Decode<'a> for ClientRequest<'a> {
    /// [`Infallible`]: a payload that cannot be read is a request all
    /// the same.
    type Error = Infallible;

    fn decode(bytes: &'a [u8]) -> Result<Self, Infallible> {
        let Some(tag) = bytes.first() else {
            return Ok(ClientRequest::Invalid(bytes));
        };
        let request = match *tag {
            0 => agents::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsCreate)
                .ok(),
            1 => agents::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsGet)
                .ok(),
            2 => agents::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsDelete)
                .ok(),
            3 => agents::message::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsMessage)
                .ok(),
            5 => agents::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsList)
                .ok(),
            6 => agents::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsEdit)
                .ok(),
            7 => agents::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTag)
                .ok(),
            8 => agents::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsUntag)
                .ok(),
            9 => agents::templates::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesCreate)
                .ok(),
            10 => agents::templates::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesGet)
                .ok(),
            11 => agents::templates::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesList)
                .ok(),
            12 => agents::templates::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesDelete)
                .ok(),
            13 => agents::templates::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesTag)
                .ok(),
            14 => agents::templates::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTemplatesUntag)
                .ok(),
            15 => standalone_tools::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsCreate)
                .ok(),
            16 => standalone_tools::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsGet)
                .ok(),
            17 => standalone_tools::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsEdit)
                .ok(),
            19 => standalone_tools::attach_agent_instance::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsAttachAgentInstance)
                .ok(),
            20 => standalone_tools::detach_agent_instance::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsDetachAgentInstance)
                .ok(),
            21 => standalone_tools::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsDelete)
                .ok(),
            22 => standalone_tools::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsList)
                .ok(),
            23 => standalone_tools::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTag)
                .ok(),
            24 => standalone_tools::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsUntag)
                .ok(),
            25 => standalone_tools::templates::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesCreate)
                .ok(),
            26 => standalone_tools::templates::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesGet)
                .ok(),
            27 => standalone_tools::templates::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesList)
                .ok(),
            28 => standalone_tools::templates::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesDelete)
                .ok(),
            29 => standalone_tools::templates::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesTag)
                .ok(),
            30 => standalone_tools::templates::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTemplatesUntag)
                .ok(),
            32 => providers::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersGet)
                .ok(),
            33 => providers::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersList)
                .ok(),
            45 => accounts::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsCreate)
                .ok(),
            46 => accounts::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsGet)
                .ok(),
            47 => accounts::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsList)
                .ok(),
            48 => accounts::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsDelete)
                .ok(),
            49 => accounts::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsEdit)
                .ok(),
            50 => accounts::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsTag)
                .ok(),
            51 => accounts::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsUntag)
                .ok(),
            52 => roles::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesCreate)
                .ok(),
            53 => roles::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesGet)
                .ok(),
            54 => roles::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesList)
                .ok(),
            55 => roles::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesDelete)
                .ok(),
            56 => roles::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesEdit)
                .ok(),
            57 => roles::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesTag)
                .ok(),
            58 => roles::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::RolesUntag)
                .ok(),
            59 => agents::download::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsDownload)
                .ok(),
            60 => agents::upload::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsUpload)
                .ok(),
            61 => agents::transfer::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTransfer)
                .ok(),
            62 => standalone_tools::download::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsDownload)
                .ok(),
            63 => standalone_tools::upload::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsUpload)
                .ok(),
            64 => standalone_tools::transfer::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTransfer)
                .ok(),
            65 => volumes::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesCreate)
                .ok(),
            66 => volumes::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesGet)
                .ok(),
            67 => volumes::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesList)
                .ok(),
            68 => volumes::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesDelete)
                .ok(),
            69 => volumes::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesEdit)
                .ok(),
            70 => volumes::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesTag)
                .ok(),
            71 => volumes::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesUntag)
                .ok(),
            72 => volumes::stat::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesStat)
                .ok(),
            73 => volumes::download::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesDownload)
                .ok(),
            74 => volumes::upload::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesUpload)
                .ok(),
            75 => volumes::transfer::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesTransfer)
                .ok(),
            76 => agents::filetree::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsFiletree)
                .ok(),
            77 => standalone_tools::filetree::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsFiletree)
                .ok(),
            78 => volumes::filetree::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesFiletree)
                .ok(),
            79 => postgres::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresGet)
                .ok(),
            80 => postgres::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresList)
                .ok(),
            81 => standalone_tools::connect::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsConnect)
                .ok(),
            83 => daemons::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsGet)
                .ok(),
            84 => daemons::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsList)
                .ok(),
            89 => dependency_tools::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsList)
                .ok(),
            90 => dependency_tools::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsGet)
                .ok(),
            92 => dependency_tools::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsTag)
                .ok(),
            93 => dependency_tools::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsUntag)
                .ok(),
            94 => dependency_tools::filetree::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsFiletree)
                .ok(),
            95 => dependency_tools::download::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsDownload)
                .ok(),
            96 => dependency_tools::upload::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsUpload)
                .ok(),
            97 => dependency_tools::transfer::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsTransfer)
                .ok(),
            101 => standalone_tools::attach_agent_template::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsAttachAgentTemplate)
                .ok(),
            102 => standalone_tools::detach_agent_template::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsDetachAgentTemplate)
                .ok(),
            109 => events::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::EventsList)
                .ok(),
            111 => info::client::request::Frame::decode(bytes)
                .map(ClientRequest::Info)
                .ok(),
            114 => logs::client::request::Frame::decode(bytes)
                .map(ClientRequest::Logs)
                .ok(),
            115 => agents::exec::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsExec)
                .ok(),
            116 => standalone_tools::exec::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsExec)
                .ok(),
            117 => dependency_tools::exec::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsExec)
                .ok(),
            118 => agents::terminal::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsTerminal)
                .ok(),
            119 => standalone_tools::terminal::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsTerminal)
                .ok(),
            120 => dependency_tools::terminal::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsTerminal)
                .ok(),
            121 => standalone_tools::frontend::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsFrontend)
                .ok(),
            122 => dependency_tools::frontend::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsFrontend)
                .ok(),
            124 => agents::connect::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsConnect)
                .ok(),
            125 => providers::daemons::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersDaemonsList)
                .ok(),
            126 => identities::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::IdentitiesList)
                .ok(),
            127 => identities::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::IdentitiesTag)
                .ok(),
            129 => identities::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::IdentitiesUntag)
                .ok(),
            130 => daemons::add::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsAdd)
                .ok(),
            131 => daemons::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsEdit)
                .ok(),
            132 => daemons::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsDelete)
                .ok(),
            133 => daemons::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsTag)
                .ok(),
            134 => daemons::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsUntag)
                .ok(),
            135 => accounts::disconnect::client::request::Frame::decode(bytes)
                .map(ClientRequest::AccountsDisconnect)
                .ok(),
            136 => providers::add::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersAdd)
                .ok(),
            137 => providers::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersEdit)
                .ok(),
            138 => providers::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersDelete)
                .ok(),
            139 => providers::enable::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersEnable)
                .ok(),
            140 => providers::disable::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersDisable)
                .ok(),
            141 => providers::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersTag)
                .ok(),
            142 => providers::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersUntag)
                .ok(),
            143 => providers::daemons::listen::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersDaemonsListen)
                .ok(),
            144 => providers::daemons::message::client::request::Frame::decode(bytes)
                .map(ClientRequest::ProvidersDaemonsMessage)
                .ok(),
            145 => images::read::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesRead)
                .ok(),
            157 => images::build::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesBuild)
                .ok(),
            158 => volumes::fuse_serve::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesFuseServe)
                .ok(),
            159 => images::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesList)
                .ok(),
            160 => images::push::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesPush)
                .ok(),
            161 => identities::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::IdentitiesGet)
                .ok(),
            162 => images::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesGet)
                .ok(),
            163 => images::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesDelete)
                .ok(),
            164 => images::publish::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesPublish)
                .ok(),
            165 => requests::listen::client::request::Frame::decode(bytes)
                .map(ClientRequest::RequestsListen)
                .ok(),
            166 => requests::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::RequestsCreate)
                .ok(),
            167 => images::merge::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesMerge)
                .ok(),
            146 => connected_standalone_tools::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsCreate)
                .ok(),
            147 => connected_standalone_tools::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsGet)
                .ok(),
            148 => connected_standalone_tools::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsList)
                .ok(),
            149 => connected_standalone_tools::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsEdit)
                .ok(),
            150 => connected_standalone_tools::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsDelete)
                .ok(),
            151 => connected_standalone_tools::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsTag)
                .ok(),
            152 => connected_standalone_tools::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsUntag)
                .ok(),
            153 => connected_standalone_tools::attach_agent_instance::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsAttachAgentInstance)
                .ok(),
            154 => connected_standalone_tools::detach_agent_instance::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsDetachAgentInstance)
                .ok(),
            155 => connected_standalone_tools::attach_agent_template::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsAttachAgentTemplate)
                .ok(),
            156 => connected_standalone_tools::detach_agent_template::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsDetachAgentTemplate)
                .ok(),
            128 => identities::login::client::request::Frame::decode(bytes)
                .map(ClientRequest::IdentitiesLogin)
                .ok(),
            168 => postgres::compartments::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsList)
                .ok(),
            169 => postgres::compartments::get::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsGet)
                .ok(),
            170 => postgres::compartments::tag::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsTag)
                .ok(),
            171 => postgres::compartments::untag::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsUntag)
                .ok(),
            172 => postgres::compartments::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsDelete)
                .ok(),
            175 => postgres::compartments::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsCreate)
                .ok(),
            176 => postgres::compartments::connect::client::request::Frame::decode(bytes)
                .map(ClientRequest::PostgresCompartmentsConnect)
                .ok(),
            177 => agents::memory_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsMemoryUsage)
                .ok(),
            178 => agents::disk_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::AgentsDiskUsage)
                .ok(),
            179 => standalone_tools::memory_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsMemoryUsage)
                .ok(),
            180 => standalone_tools::disk_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsDiskUsage)
                .ok(),
            181 => dependency_tools::memory_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsMemoryUsage)
                .ok(),
            182 => dependency_tools::disk_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsDiskUsage)
                .ok(),
            183 => connected_standalone_tools::memory_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsMemoryUsage)
                .ok(),
            184 => connected_standalone_tools::disk_usage::client::request::Frame::decode(bytes)
                .map(ClientRequest::ConnectedStandaloneToolsDiskUsage)
                .ok(),
            173 => standalone_tools::api::client::request::Frame::decode(bytes)
                .map(ClientRequest::StandaloneToolsApi)
                .ok(),
            174 => dependency_tools::api::client::request::Frame::decode(bytes)
                .map(ClientRequest::DependencyToolsApi)
                .ok(),
            _ => None,
        };
        Ok(request.unwrap_or(ClientRequest::Invalid(bytes)))
    }
}

impl fmt::Display for ClientRequest<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ClientRequest::AgentsCreate(_) => f.write_str("agents create"),
            ClientRequest::AgentsGet(_) => f.write_str("agents get"),
            ClientRequest::AgentsDelete(_) => f.write_str("agents delete"),
            ClientRequest::AgentsMessage(_) => f.write_str("agents message"),
            ClientRequest::AgentsList(_) => f.write_str("agents list"),
            ClientRequest::AgentsEdit(_) => f.write_str("agents edit"),
            ClientRequest::AgentsTag(_) => f.write_str("agents tag"),
            ClientRequest::AgentsUntag(_) => f.write_str("agents untag"),
            ClientRequest::AgentsTemplatesCreate(_) => f.write_str("agents templates create"),
            ClientRequest::AgentsTemplatesGet(_) => f.write_str("agents templates get"),
            ClientRequest::AgentsTemplatesList(_) => f.write_str("agents templates list"),
            ClientRequest::AgentsTemplatesDelete(_) => f.write_str("agents templates delete"),
            ClientRequest::AgentsTemplatesTag(_) => f.write_str("agents templates tag"),
            ClientRequest::AgentsTemplatesUntag(_) => f.write_str("agents templates untag"),
            ClientRequest::StandaloneToolsCreate(_) => f.write_str("standalone tools create"),
            ClientRequest::StandaloneToolsGet(_) => f.write_str("standalone tools get"),
            ClientRequest::StandaloneToolsEdit(_) => f.write_str("standalone tools edit"),
            ClientRequest::StandaloneToolsAttachAgentInstance(_) => f.write_str("standalone tools attach agent instance"),
            ClientRequest::StandaloneToolsDetachAgentInstance(_) => f.write_str("standalone tools detach agent instance"),
            ClientRequest::StandaloneToolsDelete(_) => f.write_str("standalone tools delete"),
            ClientRequest::StandaloneToolsList(_) => f.write_str("standalone tools list"),
            ClientRequest::StandaloneToolsTag(_) => f.write_str("standalone tools tag"),
            ClientRequest::StandaloneToolsUntag(_) => f.write_str("standalone tools untag"),
            ClientRequest::StandaloneToolsTemplatesCreate(_) => f.write_str("standalone tools templates create"),
            ClientRequest::StandaloneToolsTemplatesGet(_) => f.write_str("standalone tools templates get"),
            ClientRequest::StandaloneToolsTemplatesList(_) => f.write_str("standalone tools templates list"),
            ClientRequest::StandaloneToolsTemplatesDelete(_) => f.write_str("standalone tools templates delete"),
            ClientRequest::StandaloneToolsTemplatesTag(_) => f.write_str("standalone tools templates tag"),
            ClientRequest::StandaloneToolsTemplatesUntag(_) => f.write_str("standalone tools templates untag"),
            ClientRequest::ProvidersGet(_) => f.write_str("providers get"),
            ClientRequest::ProvidersList(_) => f.write_str("providers list"),
            ClientRequest::AccountsCreate(_) => f.write_str("accounts create"),
            ClientRequest::AccountsGet(_) => f.write_str("accounts get"),
            ClientRequest::AccountsList(_) => f.write_str("accounts list"),
            ClientRequest::AccountsDelete(_) => f.write_str("accounts delete"),
            ClientRequest::AccountsEdit(_) => f.write_str("accounts edit"),
            ClientRequest::AccountsTag(_) => f.write_str("accounts tag"),
            ClientRequest::AccountsUntag(_) => f.write_str("accounts untag"),
            ClientRequest::RolesCreate(_) => f.write_str("roles create"),
            ClientRequest::RolesGet(_) => f.write_str("roles get"),
            ClientRequest::RolesList(_) => f.write_str("roles list"),
            ClientRequest::RolesDelete(_) => f.write_str("roles delete"),
            ClientRequest::RolesEdit(_) => f.write_str("roles edit"),
            ClientRequest::RolesTag(_) => f.write_str("roles tag"),
            ClientRequest::RolesUntag(_) => f.write_str("roles untag"),
            ClientRequest::AgentsDownload(_) => f.write_str("agents download"),
            ClientRequest::AgentsUpload(_) => f.write_str("agents upload"),
            ClientRequest::AgentsTransfer(_) => f.write_str("agents transfer"),
            ClientRequest::StandaloneToolsDownload(_) => f.write_str("standalone tools download"),
            ClientRequest::StandaloneToolsUpload(_) => f.write_str("standalone tools upload"),
            ClientRequest::StandaloneToolsTransfer(_) => f.write_str("standalone tools transfer"),
            ClientRequest::VolumesCreate(_) => f.write_str("volumes create"),
            ClientRequest::VolumesGet(_) => f.write_str("volumes get"),
            ClientRequest::VolumesList(_) => f.write_str("volumes list"),
            ClientRequest::VolumesDelete(_) => f.write_str("volumes delete"),
            ClientRequest::VolumesEdit(_) => f.write_str("volumes edit"),
            ClientRequest::VolumesTag(_) => f.write_str("volumes tag"),
            ClientRequest::VolumesUntag(_) => f.write_str("volumes untag"),
            ClientRequest::VolumesStat(_) => f.write_str("volumes stat"),
            ClientRequest::VolumesDownload(_) => f.write_str("volumes download"),
            ClientRequest::VolumesUpload(_) => f.write_str("volumes upload"),
            ClientRequest::VolumesTransfer(_) => f.write_str("volumes transfer"),
            ClientRequest::AgentsFiletree(_) => f.write_str("agents filetree"),
            ClientRequest::StandaloneToolsFiletree(_) => f.write_str("standalone tools filetree"),
            ClientRequest::VolumesFiletree(_) => f.write_str("volumes filetree"),
            ClientRequest::PostgresGet(_) => f.write_str("postgres get"),
            ClientRequest::PostgresList(_) => f.write_str("postgres list"),
            ClientRequest::StandaloneToolsConnect(_) => f.write_str("standalone tools connect"),
            ClientRequest::DaemonsGet(_) => f.write_str("daemons get"),
            ClientRequest::DaemonsList(_) => f.write_str("daemons list"),
            ClientRequest::StandaloneToolsAttachAgentTemplate(_) => f.write_str("standalone tools attach agent template"),
            ClientRequest::StandaloneToolsDetachAgentTemplate(_) => f.write_str("standalone tools detach agent template"),
            ClientRequest::DependencyToolsList(_) => f.write_str("dependency tools list"),
            ClientRequest::DependencyToolsGet(_) => f.write_str("dependency tools get"),
            ClientRequest::DependencyToolsTag(_) => f.write_str("dependency tools tag"),
            ClientRequest::DependencyToolsUntag(_) => f.write_str("dependency tools untag"),
            ClientRequest::DependencyToolsFiletree(_) => f.write_str("dependency tools filetree"),
            ClientRequest::DependencyToolsDownload(_) => f.write_str("dependency tools download"),
            ClientRequest::DependencyToolsUpload(_) => f.write_str("dependency tools upload"),
            ClientRequest::DependencyToolsTransfer(_) => f.write_str("dependency tools transfer"),
            ClientRequest::EventsList(_) => f.write_str("events list"),
            ClientRequest::Info(_) => f.write_str("info"),
            ClientRequest::Logs(_) => f.write_str("logs"),
            ClientRequest::AgentsExec(_) => f.write_str("agents exec"),
            ClientRequest::StandaloneToolsExec(_) => f.write_str("standalone tools exec"),
            ClientRequest::DependencyToolsExec(_) => f.write_str("dependency tools exec"),
            ClientRequest::AgentsTerminal(_) => f.write_str("agents terminal"),
            ClientRequest::StandaloneToolsTerminal(_) => f.write_str("standalone tools terminal"),
            ClientRequest::DependencyToolsTerminal(_) => f.write_str("dependency tools terminal"),
            ClientRequest::StandaloneToolsFrontend(_) => f.write_str("standalone tools frontend"),
            ClientRequest::DependencyToolsFrontend(_) => f.write_str("dependency tools frontend"),
            ClientRequest::AgentsConnect(_) => f.write_str("agents connect"),
            ClientRequest::ProvidersDaemonsList(_) => f.write_str("providers daemons list"),
            ClientRequest::IdentitiesList(_) => f.write_str("identities list"),
            ClientRequest::IdentitiesTag(_) => f.write_str("identities tag"),
            ClientRequest::IdentitiesUntag(_) => f.write_str("identities untag"),
            ClientRequest::DaemonsAdd(_) => f.write_str("daemons add"),
            ClientRequest::DaemonsEdit(_) => f.write_str("daemons edit"),
            ClientRequest::DaemonsDelete(_) => f.write_str("daemons delete"),
            ClientRequest::DaemonsTag(_) => f.write_str("daemons tag"),
            ClientRequest::DaemonsUntag(_) => f.write_str("daemons untag"),
            ClientRequest::AccountsDisconnect(_) => f.write_str("accounts disconnect"),
            ClientRequest::ProvidersAdd(_) => f.write_str("providers add"),
            ClientRequest::ProvidersEdit(_) => f.write_str("providers edit"),
            ClientRequest::ProvidersDelete(_) => f.write_str("providers delete"),
            ClientRequest::ProvidersEnable(_) => f.write_str("providers enable"),
            ClientRequest::ProvidersDisable(_) => f.write_str("providers disable"),
            ClientRequest::ProvidersTag(_) => f.write_str("providers tag"),
            ClientRequest::ProvidersUntag(_) => f.write_str("providers untag"),
            ClientRequest::ProvidersDaemonsListen(_) => f.write_str("providers daemons listen"),
            ClientRequest::ProvidersDaemonsMessage(_) => f.write_str("providers daemons message"),
            ClientRequest::ImagesRead(_) => f.write_str("images read"),
            ClientRequest::ImagesBuild(_) => f.write_str("images build"),
            ClientRequest::VolumesFuseServe(_) => f.write_str("volumes fuse serve"),
            ClientRequest::ImagesList(_) => f.write_str("images list"),
            ClientRequest::ImagesPush(_) => f.write_str("images push"),
            ClientRequest::IdentitiesGet(_) => f.write_str("identities get"),
            ClientRequest::ImagesGet(_) => f.write_str("images get"),
            ClientRequest::ImagesDelete(_) => f.write_str("images delete"),
            ClientRequest::ImagesPublish(_) => f.write_str("images publish"),
            ClientRequest::RequestsListen(_) => f.write_str("requests listen"),
            ClientRequest::RequestsCreate(_) => f.write_str("requests create"),
            ClientRequest::ImagesMerge(_) => f.write_str("images merge"),
            ClientRequest::ConnectedStandaloneToolsCreate(_) => f.write_str("connected standalone tools create"),
            ClientRequest::ConnectedStandaloneToolsGet(_) => f.write_str("connected standalone tools get"),
            ClientRequest::ConnectedStandaloneToolsList(_) => f.write_str("connected standalone tools list"),
            ClientRequest::ConnectedStandaloneToolsEdit(_) => f.write_str("connected standalone tools edit"),
            ClientRequest::ConnectedStandaloneToolsDelete(_) => f.write_str("connected standalone tools delete"),
            ClientRequest::ConnectedStandaloneToolsTag(_) => f.write_str("connected standalone tools tag"),
            ClientRequest::ConnectedStandaloneToolsUntag(_) => f.write_str("connected standalone tools untag"),
            ClientRequest::ConnectedStandaloneToolsAttachAgentInstance(_) => f.write_str("connected standalone tools attach agent instance"),
            ClientRequest::ConnectedStandaloneToolsDetachAgentInstance(_) => f.write_str("connected standalone tools detach agent instance"),
            ClientRequest::ConnectedStandaloneToolsAttachAgentTemplate(_) => f.write_str("connected standalone tools attach agent template"),
            ClientRequest::ConnectedStandaloneToolsDetachAgentTemplate(_) => f.write_str("connected standalone tools detach agent template"),
            ClientRequest::IdentitiesLogin(_) => f.write_str("identities login"),
            ClientRequest::PostgresCompartmentsList(_) => f.write_str("postgres compartments list"),
            ClientRequest::PostgresCompartmentsGet(_) => f.write_str("postgres compartments get"),
            ClientRequest::PostgresCompartmentsTag(_) => f.write_str("postgres compartments tag"),
            ClientRequest::PostgresCompartmentsUntag(_) => f.write_str("postgres compartments untag"),
            ClientRequest::PostgresCompartmentsDelete(_) => f.write_str("postgres compartments delete"),
            ClientRequest::PostgresCompartmentsCreate(_) => f.write_str("postgres compartments create"),
            ClientRequest::PostgresCompartmentsConnect(_) => f.write_str("postgres compartments connect"),
            ClientRequest::AgentsMemoryUsage(_) => f.write_str("agents memory usage"),
            ClientRequest::AgentsDiskUsage(_) => f.write_str("agents disk usage"),
            ClientRequest::StandaloneToolsMemoryUsage(_) => f.write_str("standalone tools memory usage"),
            ClientRequest::StandaloneToolsDiskUsage(_) => f.write_str("standalone tools disk usage"),
            ClientRequest::DependencyToolsMemoryUsage(_) => f.write_str("dependency tools memory usage"),
            ClientRequest::DependencyToolsDiskUsage(_) => f.write_str("dependency tools disk usage"),
            ClientRequest::ConnectedStandaloneToolsMemoryUsage(_) => f.write_str("connected standalone tools memory usage"),
            ClientRequest::ConnectedStandaloneToolsDiskUsage(_) => f.write_str("connected standalone tools disk usage"),
            ClientRequest::StandaloneToolsApi(_) => f.write_str("standalone tools api"),
            ClientRequest::DependencyToolsApi(_) => f.write_str("dependency tools api"),
            ClientRequest::Invalid(_) => f.write_str("an invalid request"),
        }
    }
}

/// The tag of the request `path` names: the request's name as a
/// client writes it on a command line, the family and the endpoint
/// joined by `/` — `agents/create`, `standalone_tools/templates/list`,
/// `daemons/add` — which is the module path of the
/// endpoint, slashed. `None` for a name that is no request.
pub fn tag(path: &str) -> Option<u8> {
    match path {
        "agents/create" => Some(0),
        "agents/get" => Some(1),
        "agents/delete" => Some(2),
        "agents/message" => Some(3),
        "agents/list" => Some(5),
        "agents/edit" => Some(6),
        "agents/tag" => Some(7),
        "agents/untag" => Some(8),
        "agents/templates/create" => Some(9),
        "agents/templates/get" => Some(10),
        "agents/templates/list" => Some(11),
        "agents/templates/delete" => Some(12),
        "agents/templates/tag" => Some(13),
        "agents/templates/untag" => Some(14),
        "standalone_tools/create" => Some(15),
        "standalone_tools/get" => Some(16),
        "standalone_tools/edit" => Some(17),
        "standalone_tools/attach_agent_instance" => Some(19),
        "standalone_tools/detach_agent_instance" => Some(20),
        "standalone_tools/delete" => Some(21),
        "standalone_tools/list" => Some(22),
        "standalone_tools/tag" => Some(23),
        "standalone_tools/untag" => Some(24),
        "standalone_tools/templates/create" => Some(25),
        "standalone_tools/templates/get" => Some(26),
        "standalone_tools/templates/list" => Some(27),
        "standalone_tools/templates/delete" => Some(28),
        "standalone_tools/templates/tag" => Some(29),
        "standalone_tools/templates/untag" => Some(30),
        "providers/get" => Some(32),
        "providers/list" => Some(33),
        "accounts/create" => Some(45),
        "accounts/get" => Some(46),
        "accounts/list" => Some(47),
        "accounts/delete" => Some(48),
        "accounts/edit" => Some(49),
        "accounts/tag" => Some(50),
        "accounts/untag" => Some(51),
        "roles/create" => Some(52),
        "roles/get" => Some(53),
        "roles/list" => Some(54),
        "roles/delete" => Some(55),
        "roles/edit" => Some(56),
        "roles/tag" => Some(57),
        "roles/untag" => Some(58),
        "agents/download" => Some(59),
        "agents/upload" => Some(60),
        "agents/transfer" => Some(61),
        "standalone_tools/download" => Some(62),
        "standalone_tools/upload" => Some(63),
        "standalone_tools/transfer" => Some(64),
        "volumes/create" => Some(65),
        "volumes/get" => Some(66),
        "volumes/list" => Some(67),
        "volumes/delete" => Some(68),
        "volumes/edit" => Some(69),
        "volumes/tag" => Some(70),
        "volumes/untag" => Some(71),
        "volumes/stat" => Some(72),
        "volumes/download" => Some(73),
        "volumes/upload" => Some(74),
        "volumes/transfer" => Some(75),
        "agents/filetree" => Some(76),
        "standalone_tools/filetree" => Some(77),
        "volumes/filetree" => Some(78),
        "postgres/get" => Some(79),
        "postgres/list" => Some(80),
        "standalone_tools/connect" => Some(81),
        "daemons/get" => Some(83),
        "daemons/list" => Some(84),
        "dependency_tools/list" => Some(89),
        "dependency_tools/get" => Some(90),
        "dependency_tools/tag" => Some(92),
        "dependency_tools/untag" => Some(93),
        "dependency_tools/filetree" => Some(94),
        "dependency_tools/download" => Some(95),
        "dependency_tools/upload" => Some(96),
        "dependency_tools/transfer" => Some(97),
        "standalone_tools/attach_agent_template" => Some(101),
        "standalone_tools/detach_agent_template" => Some(102),
        "events/list" => Some(109),
        "info" => Some(111),
        "logs" => Some(114),
        "agents/exec" => Some(115),
        "standalone_tools/exec" => Some(116),
        "dependency_tools/exec" => Some(117),
        "agents/terminal" => Some(118),
        "standalone_tools/terminal" => Some(119),
        "dependency_tools/terminal" => Some(120),
        "standalone_tools/frontend" => Some(121),
        "dependency_tools/frontend" => Some(122),
        "agents/connect" => Some(124),
        "providers/daemons/list" => Some(125),
        "identities/list" => Some(126),
        "identities/tag" => Some(127),
        "identities/untag" => Some(129),
        "daemons/add" => Some(130),
        "daemons/edit" => Some(131),
        "daemons/delete" => Some(132),
        "daemons/tag" => Some(133),
        "daemons/untag" => Some(134),
        "accounts/disconnect" => Some(135),
        "providers/add" => Some(136),
        "providers/edit" => Some(137),
        "providers/delete" => Some(138),
        "providers/enable" => Some(139),
        "providers/disable" => Some(140),
        "providers/tag" => Some(141),
        "providers/untag" => Some(142),
        "providers/daemons/listen" => Some(143),
        "providers/daemons/message" => Some(144),
        "images/read" => Some(145),
        "images/build" => Some(157),
        "volumes/fuse_serve" => Some(158),
        "images/list" => Some(159),
        "images/push" => Some(160),
        "identities/get" => Some(161),
        "images/get" => Some(162),
        "images/delete" => Some(163),
        "images/publish" => Some(164),
        "requests/listen" => Some(165),
        "requests/create" => Some(166),
        "images/merge" => Some(167),
        "connected_standalone_tools/create" => Some(146),
        "connected_standalone_tools/get" => Some(147),
        "connected_standalone_tools/list" => Some(148),
        "connected_standalone_tools/edit" => Some(149),
        "connected_standalone_tools/delete" => Some(150),
        "connected_standalone_tools/tag" => Some(151),
        "connected_standalone_tools/untag" => Some(152),
        "connected_standalone_tools/attach_agent_instance" => Some(153),
        "connected_standalone_tools/detach_agent_instance" => Some(154),
        "connected_standalone_tools/attach_agent_template" => Some(155),
        "connected_standalone_tools/detach_agent_template" => Some(156),
        "identities/login" => Some(128),
        "postgres/compartments/list" => Some(168),
        "postgres/compartments/get" => Some(169),
        "postgres/compartments/tag" => Some(170),
        "postgres/compartments/untag" => Some(171),
        "postgres/compartments/delete" => Some(172),
        "standalone_tools/api" => Some(173),
        "dependency_tools/api" => Some(174),
        "postgres/compartments/create" => Some(175),
        "postgres/compartments/connect" => Some(176),
        "agents/memory_usage" => Some(177),
        "agents/disk_usage" => Some(178),
        "standalone_tools/memory_usage" => Some(179),
        "standalone_tools/disk_usage" => Some(180),
        "dependency_tools/memory_usage" => Some(181),
        "dependency_tools/disk_usage" => Some(182),
        "connected_standalone_tools/memory_usage" => Some(183),
        "connected_standalone_tools/disk_usage" => Some(184),
        _ => None,
    }
}

impl ClientRequest<'_> {
    /// The request's name, as [`tag`] reads it; an invalid request has
    /// none and is the empty string.
    pub fn path(&self) -> &'static str {
        match self {
            ClientRequest::AgentsCreate(_) => "agents/create",
            ClientRequest::AgentsGet(_) => "agents/get",
            ClientRequest::AgentsDelete(_) => "agents/delete",
            ClientRequest::AgentsMessage(_) => "agents/message",
            ClientRequest::AgentsList(_) => "agents/list",
            ClientRequest::AgentsEdit(_) => "agents/edit",
            ClientRequest::AgentsTag(_) => "agents/tag",
            ClientRequest::AgentsUntag(_) => "agents/untag",
            ClientRequest::AgentsTemplatesCreate(_) => "agents/templates/create",
            ClientRequest::AgentsTemplatesGet(_) => "agents/templates/get",
            ClientRequest::AgentsTemplatesList(_) => "agents/templates/list",
            ClientRequest::AgentsTemplatesDelete(_) => "agents/templates/delete",
            ClientRequest::AgentsTemplatesTag(_) => "agents/templates/tag",
            ClientRequest::AgentsTemplatesUntag(_) => "agents/templates/untag",
            ClientRequest::StandaloneToolsCreate(_) => "standalone_tools/create",
            ClientRequest::StandaloneToolsGet(_) => "standalone_tools/get",
            ClientRequest::StandaloneToolsEdit(_) => "standalone_tools/edit",
            ClientRequest::StandaloneToolsAttachAgentInstance(_) => "standalone_tools/attach_agent_instance",
            ClientRequest::StandaloneToolsDetachAgentInstance(_) => "standalone_tools/detach_agent_instance",
            ClientRequest::StandaloneToolsDelete(_) => "standalone_tools/delete",
            ClientRequest::StandaloneToolsList(_) => "standalone_tools/list",
            ClientRequest::StandaloneToolsTag(_) => "standalone_tools/tag",
            ClientRequest::StandaloneToolsUntag(_) => "standalone_tools/untag",
            ClientRequest::StandaloneToolsTemplatesCreate(_) => "standalone_tools/templates/create",
            ClientRequest::StandaloneToolsTemplatesGet(_) => "standalone_tools/templates/get",
            ClientRequest::StandaloneToolsTemplatesList(_) => "standalone_tools/templates/list",
            ClientRequest::StandaloneToolsTemplatesDelete(_) => "standalone_tools/templates/delete",
            ClientRequest::StandaloneToolsTemplatesTag(_) => "standalone_tools/templates/tag",
            ClientRequest::StandaloneToolsTemplatesUntag(_) => "standalone_tools/templates/untag",
            ClientRequest::ProvidersGet(_) => "providers/get",
            ClientRequest::ProvidersList(_) => "providers/list",
            ClientRequest::AccountsCreate(_) => "accounts/create",
            ClientRequest::AccountsGet(_) => "accounts/get",
            ClientRequest::AccountsList(_) => "accounts/list",
            ClientRequest::AccountsDelete(_) => "accounts/delete",
            ClientRequest::AccountsEdit(_) => "accounts/edit",
            ClientRequest::AccountsTag(_) => "accounts/tag",
            ClientRequest::AccountsUntag(_) => "accounts/untag",
            ClientRequest::RolesCreate(_) => "roles/create",
            ClientRequest::RolesGet(_) => "roles/get",
            ClientRequest::RolesList(_) => "roles/list",
            ClientRequest::RolesDelete(_) => "roles/delete",
            ClientRequest::RolesEdit(_) => "roles/edit",
            ClientRequest::RolesTag(_) => "roles/tag",
            ClientRequest::RolesUntag(_) => "roles/untag",
            ClientRequest::AgentsDownload(_) => "agents/download",
            ClientRequest::AgentsUpload(_) => "agents/upload",
            ClientRequest::AgentsTransfer(_) => "agents/transfer",
            ClientRequest::StandaloneToolsDownload(_) => "standalone_tools/download",
            ClientRequest::StandaloneToolsUpload(_) => "standalone_tools/upload",
            ClientRequest::StandaloneToolsTransfer(_) => "standalone_tools/transfer",
            ClientRequest::VolumesCreate(_) => "volumes/create",
            ClientRequest::VolumesGet(_) => "volumes/get",
            ClientRequest::VolumesList(_) => "volumes/list",
            ClientRequest::VolumesDelete(_) => "volumes/delete",
            ClientRequest::VolumesEdit(_) => "volumes/edit",
            ClientRequest::VolumesTag(_) => "volumes/tag",
            ClientRequest::VolumesUntag(_) => "volumes/untag",
            ClientRequest::VolumesStat(_) => "volumes/stat",
            ClientRequest::VolumesDownload(_) => "volumes/download",
            ClientRequest::VolumesUpload(_) => "volumes/upload",
            ClientRequest::VolumesTransfer(_) => "volumes/transfer",
            ClientRequest::AgentsFiletree(_) => "agents/filetree",
            ClientRequest::StandaloneToolsFiletree(_) => "standalone_tools/filetree",
            ClientRequest::VolumesFiletree(_) => "volumes/filetree",
            ClientRequest::PostgresGet(_) => "postgres/get",
            ClientRequest::PostgresList(_) => "postgres/list",
            ClientRequest::StandaloneToolsConnect(_) => "standalone_tools/connect",
            ClientRequest::DaemonsGet(_) => "daemons/get",
            ClientRequest::DaemonsList(_) => "daemons/list",
            ClientRequest::StandaloneToolsAttachAgentTemplate(_) => "standalone_tools/attach_agent_template",
            ClientRequest::StandaloneToolsDetachAgentTemplate(_) => "standalone_tools/detach_agent_template",
            ClientRequest::DependencyToolsList(_) => "dependency_tools/list",
            ClientRequest::DependencyToolsGet(_) => "dependency_tools/get",
            ClientRequest::DependencyToolsTag(_) => "dependency_tools/tag",
            ClientRequest::DependencyToolsUntag(_) => "dependency_tools/untag",
            ClientRequest::DependencyToolsFiletree(_) => "dependency_tools/filetree",
            ClientRequest::DependencyToolsDownload(_) => "dependency_tools/download",
            ClientRequest::DependencyToolsUpload(_) => "dependency_tools/upload",
            ClientRequest::DependencyToolsTransfer(_) => "dependency_tools/transfer",
            ClientRequest::EventsList(_) => "events/list",
            ClientRequest::Info(_) => "info",
            ClientRequest::Logs(_) => "logs",
            ClientRequest::AgentsExec(_) => "agents/exec",
            ClientRequest::StandaloneToolsExec(_) => "standalone_tools/exec",
            ClientRequest::DependencyToolsExec(_) => "dependency_tools/exec",
            ClientRequest::AgentsTerminal(_) => "agents/terminal",
            ClientRequest::StandaloneToolsTerminal(_) => "standalone_tools/terminal",
            ClientRequest::DependencyToolsTerminal(_) => "dependency_tools/terminal",
            ClientRequest::StandaloneToolsFrontend(_) => "standalone_tools/frontend",
            ClientRequest::DependencyToolsFrontend(_) => "dependency_tools/frontend",
            ClientRequest::AgentsConnect(_) => "agents/connect",
            ClientRequest::ProvidersDaemonsList(_) => "providers/daemons/list",
            ClientRequest::IdentitiesList(_) => "identities/list",
            ClientRequest::IdentitiesTag(_) => "identities/tag",
            ClientRequest::IdentitiesUntag(_) => "identities/untag",
            ClientRequest::DaemonsAdd(_) => "daemons/add",
            ClientRequest::DaemonsEdit(_) => "daemons/edit",
            ClientRequest::DaemonsDelete(_) => "daemons/delete",
            ClientRequest::DaemonsTag(_) => "daemons/tag",
            ClientRequest::DaemonsUntag(_) => "daemons/untag",
            ClientRequest::AccountsDisconnect(_) => "accounts/disconnect",
            ClientRequest::ProvidersAdd(_) => "providers/add",
            ClientRequest::ProvidersEdit(_) => "providers/edit",
            ClientRequest::ProvidersDelete(_) => "providers/delete",
            ClientRequest::ProvidersEnable(_) => "providers/enable",
            ClientRequest::ProvidersDisable(_) => "providers/disable",
            ClientRequest::ProvidersTag(_) => "providers/tag",
            ClientRequest::ProvidersUntag(_) => "providers/untag",
            ClientRequest::ProvidersDaemonsListen(_) => "providers/daemons/listen",
            ClientRequest::ProvidersDaemonsMessage(_) => "providers/daemons/message",
            ClientRequest::ImagesRead(_) => "images/read",
            ClientRequest::ImagesBuild(_) => "images/build",
            ClientRequest::VolumesFuseServe(_) => "volumes/fuse_serve",
            ClientRequest::ImagesList(_) => "images/list",
            ClientRequest::ImagesPush(_) => "images/push",
            ClientRequest::IdentitiesGet(_) => "identities/get",
            ClientRequest::ImagesGet(_) => "images/get",
            ClientRequest::ImagesDelete(_) => "images/delete",
            ClientRequest::ImagesPublish(_) => "images/publish",
            ClientRequest::RequestsListen(_) => "requests/listen",
            ClientRequest::RequestsCreate(_) => "requests/create",
            ClientRequest::ImagesMerge(_) => "images/merge",
            ClientRequest::ConnectedStandaloneToolsCreate(_) => "connected_standalone_tools/create",
            ClientRequest::ConnectedStandaloneToolsGet(_) => "connected_standalone_tools/get",
            ClientRequest::ConnectedStandaloneToolsList(_) => "connected_standalone_tools/list",
            ClientRequest::ConnectedStandaloneToolsEdit(_) => "connected_standalone_tools/edit",
            ClientRequest::ConnectedStandaloneToolsDelete(_) => "connected_standalone_tools/delete",
            ClientRequest::ConnectedStandaloneToolsTag(_) => "connected_standalone_tools/tag",
            ClientRequest::ConnectedStandaloneToolsUntag(_) => "connected_standalone_tools/untag",
            ClientRequest::ConnectedStandaloneToolsAttachAgentInstance(_) => "connected_standalone_tools/attach_agent_instance",
            ClientRequest::ConnectedStandaloneToolsDetachAgentInstance(_) => "connected_standalone_tools/detach_agent_instance",
            ClientRequest::ConnectedStandaloneToolsAttachAgentTemplate(_) => "connected_standalone_tools/attach_agent_template",
            ClientRequest::ConnectedStandaloneToolsDetachAgentTemplate(_) => "connected_standalone_tools/detach_agent_template",
            ClientRequest::IdentitiesLogin(_) => "identities/login",
            ClientRequest::PostgresCompartmentsList(_) => "postgres/compartments/list",
            ClientRequest::PostgresCompartmentsGet(_) => "postgres/compartments/get",
            ClientRequest::PostgresCompartmentsTag(_) => "postgres/compartments/tag",
            ClientRequest::PostgresCompartmentsUntag(_) => "postgres/compartments/untag",
            ClientRequest::PostgresCompartmentsDelete(_) => "postgres/compartments/delete",
            ClientRequest::PostgresCompartmentsCreate(_) => "postgres/compartments/create",
            ClientRequest::PostgresCompartmentsConnect(_) => "postgres/compartments/connect",
            ClientRequest::AgentsMemoryUsage(_) => "agents/memory_usage",
            ClientRequest::AgentsDiskUsage(_) => "agents/disk_usage",
            ClientRequest::StandaloneToolsMemoryUsage(_) => "standalone_tools/memory_usage",
            ClientRequest::StandaloneToolsDiskUsage(_) => "standalone_tools/disk_usage",
            ClientRequest::DependencyToolsMemoryUsage(_) => "dependency_tools/memory_usage",
            ClientRequest::DependencyToolsDiskUsage(_) => "dependency_tools/disk_usage",
            ClientRequest::ConnectedStandaloneToolsMemoryUsage(_) => "connected_standalone_tools/memory_usage",
            ClientRequest::ConnectedStandaloneToolsDiskUsage(_) => "connected_standalone_tools/disk_usage",
            ClientRequest::StandaloneToolsApi(_) => "standalone_tools/api",
            ClientRequest::DependencyToolsApi(_) => "dependency_tools/api",
            ClientRequest::Invalid(_) => "",
        }
    }
}

/// What each request says of cancels, by its payload: the table a
/// connection carrying a daemon's requests is opened with, at either end
/// — [`Session::new`](crate::wire::server::session::Session::new) and
/// [`Handle::open`](crate::wire::client::handle::Handle::open). See
/// [`cancel`](crate::wire::cancel).
///
/// The rules:
///
/// 1. A request is known by the tag its payload leads with, the one
///    [`ClientRequest`] is decoded by; nothing else of it is read.
/// 2. A request that has a `client::channel_request` says so itself,
///    in the `CANCELS` beside its frame, and this names it.
/// 3. Every other request — one that answers once, an unknown tag, an
///    empty payload — has nothing that is cancelled.
pub fn cancels(payload: &[u8]) -> crate::wire::cancel::Cancels {
    let Some(tag) = payload.first() else {
        return crate::wire::cancel::Cancels::NONE;
    };
    match *tag {
        3 => agents::message::client::channel_request::CANCELS,
        5 => agents::list::client::channel_request::CANCELS,
        11 => agents::templates::list::client::channel_request::CANCELS,
        22 => standalone_tools::list::client::channel_request::CANCELS,
        27 => standalone_tools::templates::list::client::channel_request::CANCELS,
        33 => providers::list::client::channel_request::CANCELS,
        47 => accounts::list::client::channel_request::CANCELS,
        54 => roles::list::client::channel_request::CANCELS,
        59 => agents::download::client::channel_request::CANCELS,
        60 => agents::upload::client::channel_request::CANCELS,
        62 => standalone_tools::download::client::channel_request::CANCELS,
        63 => standalone_tools::upload::client::channel_request::CANCELS,
        67 => volumes::list::client::channel_request::CANCELS,
        73 => volumes::download::client::channel_request::CANCELS,
        74 => volumes::upload::client::channel_request::CANCELS,
        76 => agents::filetree::client::channel_request::CANCELS,
        77 => standalone_tools::filetree::client::channel_request::CANCELS,
        80 => postgres::list::client::channel_request::CANCELS,
        81 => standalone_tools::connect::client::channel_request::CANCELS,
        84 => daemons::list::client::channel_request::CANCELS,
        89 => dependency_tools::list::client::channel_request::CANCELS,
        94 => dependency_tools::filetree::client::channel_request::CANCELS,
        95 => dependency_tools::download::client::channel_request::CANCELS,
        96 => dependency_tools::upload::client::channel_request::CANCELS,
        109 => events::list::client::channel_request::CANCELS,
        114 => logs::client::channel_request::CANCELS,
        115 => agents::exec::client::channel_request::CANCELS,
        116 => standalone_tools::exec::client::channel_request::CANCELS,
        117 => dependency_tools::exec::client::channel_request::CANCELS,
        118 => agents::terminal::client::channel_request::CANCELS,
        119 => standalone_tools::terminal::client::channel_request::CANCELS,
        120 => dependency_tools::terminal::client::channel_request::CANCELS,
        121 => standalone_tools::frontend::client::channel_request::CANCELS,
        122 => dependency_tools::frontend::client::channel_request::CANCELS,
        124 => agents::connect::client::channel_request::CANCELS,
        125 => providers::daemons::list::client::channel_request::CANCELS,
        143 => providers::daemons::listen::client::channel_request::CANCELS,
        144 => providers::daemons::message::client::channel_request::CANCELS,
        145 => images::read::client::channel_request::CANCELS,
        157 => images::build::client::channel_request::CANCELS,
        158 => volumes::fuse_serve::client::channel_request::CANCELS,
        159 => images::list::client::channel_request::CANCELS,
        160 => images::push::client::channel_request::CANCELS,
        164 => images::publish::client::channel_request::CANCELS,
        165 => requests::listen::client::channel_request::CANCELS,
        166 => requests::create::client::channel_request::CANCELS,
        167 => images::merge::client::channel_request::CANCELS,
        148 => connected_standalone_tools::list::client::channel_request::CANCELS,
        128 => identities::login::client::channel_request::CANCELS,
        168 => postgres::compartments::list::client::channel_request::CANCELS,
        176 => postgres::compartments::connect::client::channel_request::CANCELS,
        173 => standalone_tools::api::client::channel_request::CANCELS,
        174 => dependency_tools::api::client::channel_request::CANCELS,
        61 => agents::transfer::client::channel_request::CANCELS,
        64 => standalone_tools::transfer::client::channel_request::CANCELS,
        75 => volumes::transfer::client::channel_request::CANCELS,
        78 => volumes::filetree::client::channel_request::CANCELS,
        97 => dependency_tools::transfer::client::channel_request::CANCELS,
        _ => crate::wire::cancel::Cancels::NONE,
    }
}
