//! Every request, to its handler.

use chrono::Utc;
use diverge_sdk::civilization::endpoints::ClientRequest;
use diverge_sdk::shared::error::Error;
use diverge_sdk::wire::decode::{Decode as _, over};
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use std::sync::Arc;

use super::{accounts, agents, civilizations, events, identities, images, info, logs, postgres, providers, relay, requests, tools, usage};
use crate::authorizers::{self, Decision};
use crate::containers::Arrival;
use crate::civilization::Civilization;
use crate::judge::Who;

/// Read `payload` as the request that opened `scope` and hand it to
/// its handler, which answers and finishes the scope — or, when it
/// carries `relay`, to the [`relay`] conduit, which serves it on the
/// civilization named as the account named and carries the answers, the
/// member taken out of what goes on.
///
/// Before either, the request is put to its caller's authorizer. The
/// rules:
///
/// 1. **Every request is asked about, once**, here, before it is relayed
///    or served: see [`authorize`](crate::authorizers::authorize).
///    A payload that is no request is not.
/// 2. **Then it is logged**, with what came of asking, in its caller's
///    command log: see [`commands::record`](crate::commands::record).
///    `before` is the moment before it is, for a request that deletes
///    what came before itself.
/// 3. **Not authorized, it is answered in its own words**:
///    `Unauthorized`, `UnauthorizedWithMessage` where the authorizer said
///    more, or `UnauthorizedWithError` where no answer came.
/// 4. **A caller that leaves is waited for no longer.** Its cancel, or
///    its connection gone, ends the wait: the request is logged as one
///    its authorizer gave no answer to, not served, and finished with
///    nothing before it.
/// 5. **What it holds, it holds meanwhile**: `arrival` and `relayed`
///    below, so that later messages of the same party to the same agent,
///    and later messages of the same line, wait with it.
/// 6. **Refused, it lets go of them first**, before its answer is
///    written, so that a caller that reads slowly holds nobody's place.
/// 7. **Over [`MAX_VALUE_SIZE`](diverge_sdk::MAX_VALUE_SIZE), it is none
///    of this**: it is answered its own `Error` before anything is asked,
///    and is not logged.
///
/// `arrival` is the request's place in its agent's order — see
/// [`Arrivals`](crate::containers::Arrivals) — and is a message's
/// alone, taken as it was read: a message served here hands it to its
/// handler, which admits the message in it; one relayed on was given
/// none, since the civilization it is relayed to orders it; and nothing
/// else has one.
///
/// `relayed` is the place of a message that carries a relay in the
/// line of the civilization it is relayed to, taken as it was read — see
/// [`Relays`](relay::Relays) — so that its sender's are handed on in the order
/// they were read here, and read there in that order; nothing
/// else has one.
///
/// One arm per request of the wire, so that a request added to the
/// SDK is a request this cannot compile without. Every one of the
/// requests has a handler. A payload that is no request at all is
/// finished with nothing before it, which is what the wire means by a
/// request that was not served.
pub async fn dispatch(scope: ScopeHandle, payload: &[u8], mut arrival: Option<Arrival>, relayed: Option<relay::Place>, who: Who, civilization: &Arc<Civilization>) {
    let mut before = Utc::now();
    let request = ClientRequest::decode(payload).unwrap_or_else(|never| match never {});
    // Rule 7.
    if over(payload.get(1..).unwrap_or_default()) {
        if let Some(mut arrival) = arrival {
            arrival.leave().await;
        }
        drop(relayed);
        if let Some(answer) = request.error(Error::too_large("civilization", "the request")) {
            scope.send_response(&answer).await;
        }
        return scope.send_response_finish().await;
    }
    // Rule 1.
    if !matches!(request, ClientRequest::Invalid(_)) {
        let path = request.path();
        // Rule 4.
        let gone = async {
            scope.over().await;
        };
        let asked = authorizers::authorize(path, payload, &who, arrival.as_mut(), gone, civilization).await;
        // Rule 2.
        before = Utc::now();
        crate::commands::record(path, payload, &who, &asked, civilization);
        // Rules 3 and 6.
        let refusal = match asked.decision {
            Decision::Authorized => None,
            Decision::Unauthorized(None) => Some(request.unauthorized()),
            Decision::Unauthorized(Some(message)) => Some(request.unauthorized_with_message(message)),
            Decision::Failed(error) => Some(request.unauthorized_with_error(error)),
            // Rule 4: nobody is there to be answered.
            Decision::Left => Some(None),
        };
        if let Some(refusal) = refusal {
            if let Some(mut arrival) = arrival {
                arrival.leave().await;
            }
            drop(relayed);
            if let Some(answer) = refusal {
                scope.send_response(&answer).await;
            }
            return scope.send_response_finish().await;
        }
    }
    if let Some((relay, bytes)) = relay::peel(payload) {
        return relay::serve(scope, &request, bytes, relay, relayed, civilization).await;
    }
    match request {
        ClientRequest::AgentsCreate(frame) => agents::create::handle(scope, frame, who, civilization).await,
        ClientRequest::AgentsGet(frame) => agents::get::handle(scope, frame, civilization).await,
        ClientRequest::AgentsDelete(frame) => agents::delete::handle(scope, frame, civilization).await,
        ClientRequest::AgentsMessage(frame) => agents::message::handle(scope, frame, arrival, who, civilization).await,
        ClientRequest::AgentsList(frame) => agents::list::handle(scope, frame, civilization).await,
        ClientRequest::AgentsRename(frame) => agents::rename::handle(scope, frame, civilization).await,
        ClientRequest::AgentsAttach(frame) => agents::attach::handle(scope, frame, who, civilization).await,
        ClientRequest::AgentsDetach(frame) => agents::detach::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTag(frame) => agents::tag::handle(scope, frame, civilization).await,
        ClientRequest::AgentsUntag(frame) => agents::untag::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTemplatesCreate(frame) => agents::templates::create::handle(scope, frame, who, civilization).await,
        ClientRequest::AgentsTemplatesGet(frame) => agents::templates::get::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTemplatesList(frame) => agents::templates::list::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTemplatesDelete(frame) => agents::templates::delete::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTemplatesTag(frame) => agents::templates::tag::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTemplatesUntag(frame) => agents::templates::untag::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTemplatesCreate(frame) => tools::templates::create::handle(scope, frame, who, civilization).await,
        ClientRequest::ToolsTemplatesGet(frame) => tools::templates::get::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTemplatesList(frame) => tools::templates::list::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTemplatesDelete(frame) => tools::templates::delete::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTemplatesTag(frame) => tools::templates::tag::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTemplatesUntag(frame) => tools::templates::untag::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersGet(frame) => providers::get::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersList(frame) => providers::list::handle(scope, frame, civilization).await,
        ClientRequest::AccountsCreate(frame) => accounts::create::handle(scope, frame, who, civilization).await,
        ClientRequest::AccountsGet(frame) => accounts::get::handle(scope, frame, civilization).await,
        ClientRequest::AccountsList(frame) => accounts::list::handle(scope, frame, who, civilization).await,
        ClientRequest::AccountsDelete(frame) => accounts::delete::handle(scope, frame, who, civilization).await,
        ClientRequest::AccountsDisconnect(frame) => accounts::disconnect::handle(scope, frame, who, civilization).await,
        ClientRequest::AccountsEdit(frame) => accounts::edit::handle(scope, frame, who, civilization).await,
        ClientRequest::AccountsTag(frame) => accounts::tag::handle(scope, frame, civilization).await,
        ClientRequest::AccountsUntag(frame) => accounts::untag::handle(scope, frame, civilization).await,
        ClientRequest::AgentsDownload(frame) => agents::download::handle(scope, frame, civilization).await,
        ClientRequest::AgentsUpload(frame) => agents::upload::handle(scope, frame, civilization).await,
        ClientRequest::AgentsTransfer(frame) => agents::transfer::handle(scope, frame, civilization).await,
        ClientRequest::AgentsFiletree(frame) => agents::filetree::handle(scope, frame, civilization).await,
        ClientRequest::AgentsExec(frame) => agents::exec::handle(scope, frame, civilization).await,
        ClientRequest::AgentsMemoryUsage(frame) => agents::usage::handle(scope, frame.agent, usage::Which::Memory, civilization).await,
        ClientRequest::AgentsDiskUsage(frame) => agents::usage::handle(scope, frame.agent, usage::Which::Disk, civilization).await,
        ClientRequest::ToolsMemoryUsage(frame) => tools::usage::handle(scope, frame.tool, usage::Which::Memory, civilization).await,
        ClientRequest::ToolsDiskUsage(frame) => tools::usage::handle(scope, frame.tool, usage::Which::Disk, civilization).await,
        ClientRequest::AgentsTerminal(frame) => agents::terminal::handle(scope, frame, civilization).await,
        ClientRequest::AgentsConnect(frame) => agents::connect::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersAdd(frame) => providers::add::handle(scope, frame, who, civilization).await,
        ClientRequest::ProvidersEdit(frame) => providers::edit::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersDelete(frame) => providers::delete::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersEnable(frame) => providers::enable::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersDisable(frame) => providers::disable::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersTag(frame) => providers::tag::handle(scope, frame, civilization).await,
        ClientRequest::ProvidersUntag(frame) => providers::untag::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesList(frame) => identities::list::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesTag(frame) => identities::tag::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesUntag(frame) => identities::untag::handle(scope, frame, civilization).await,
        ClientRequest::CivilizationsAdd(frame) => civilizations::add::handle(scope, frame, who, civilization).await,
        ClientRequest::CivilizationsEdit(frame) => civilizations::edit::handle(scope, frame, civilization).await,
        ClientRequest::CivilizationsDelete(frame) => civilizations::delete::handle(scope, frame, civilization).await,
        ClientRequest::CivilizationsTag(frame) => civilizations::tag::handle(scope, frame, civilization).await,
        ClientRequest::CivilizationsUntag(frame) => civilizations::untag::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesLogin(frame) => identities::login::handle(scope, frame, civilization).await,
        ClientRequest::PostgresGet(frame) => postgres::get::handle(scope, frame, civilization).await,
        ClientRequest::PostgresList(frame) => postgres::list::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsList(frame) => postgres::compartments::list::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsGet(frame) => postgres::compartments::get::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsTag(frame) => postgres::compartments::tag::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsUntag(frame) => postgres::compartments::untag::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsDelete(frame) => postgres::compartments::delete::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsCreate(frame) => postgres::compartments::create::handle(scope, frame, civilization).await,
        ClientRequest::PostgresCompartmentsConnect(frame) => postgres::compartments::connect::handle(scope, frame, who, civilization).await,
        ClientRequest::CivilizationsGet(frame) => civilizations::get::handle(scope, frame, civilization).await,
        ClientRequest::CivilizationsList(frame) => civilizations::list::handle(scope, frame, civilization).await,
        ClientRequest::ToolsList(frame) => tools::list::handle(scope, frame, civilization).await,
        ClientRequest::ToolsGet(frame) => tools::get::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTag(frame) => tools::tag::handle(scope, frame, civilization).await,
        ClientRequest::ToolsUntag(frame) => tools::untag::handle(scope, frame, civilization).await,
        ClientRequest::ToolsDelete(frame) => tools::delete::handle(scope, frame, civilization).await,
        ClientRequest::ToolsFiletree(frame) => tools::filetree::handle(scope, frame, civilization).await,
        ClientRequest::ToolsExec(frame) => tools::exec::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTerminal(frame) => tools::terminal::handle(scope, frame, civilization).await,
        ClientRequest::ToolsFrontend(frame) => tools::frontend::handle(scope, frame, who, civilization).await,
        ClientRequest::ToolsApi(frame) => tools::api::handle(scope, frame, who, civilization).await,
        ClientRequest::ToolsDownload(frame) => tools::download::handle(scope, frame, civilization).await,
        ClientRequest::ToolsUpload(frame) => tools::upload::handle(scope, frame, civilization).await,
        ClientRequest::ToolsTransfer(frame) => tools::transfer::handle(scope, frame, civilization).await,
        ClientRequest::EventsList(frame) => events::list::handle(scope, frame, civilization).await,
        ClientRequest::ImagesRead(frame) => images::read::handle(scope, frame, civilization).await,
        ClientRequest::ImagesList(frame) => images::list::handle(scope, frame, civilization).await,
        ClientRequest::ImagesPush(frame) => images::push::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesDelete(frame) => identities::delete::handle(scope, frame, civilization).await,
        ClientRequest::IdentitiesGet(frame) => identities::get::handle(scope, frame, civilization).await,
        ClientRequest::ImagesGet(frame) => images::get::handle(scope, frame, civilization).await,
        ClientRequest::ImagesDelete(frame) => images::delete::handle(scope, frame, civilization).await,
        ClientRequest::ImagesPublish(frame) => images::publish::handle(scope, frame, civilization).await,
        ClientRequest::RequestsList(frame) => requests::list::handle(scope, frame, who, civilization).await,
        ClientRequest::RequestsRespond(frame) => requests::respond::handle(scope, frame, who, civilization).await,
        ClientRequest::RequestsCreate(frame) => requests::create::handle(scope, frame, who, civilization).await,
        ClientRequest::ImagesMerge(frame) => images::merge::handle(scope, frame, civilization).await,
        ClientRequest::Info(_) => info::handle(scope).await,
        ClientRequest::LogsList(frame) => logs::list::handle(scope, frame, civilization).await,
        ClientRequest::LogsAccountsDelete(frame) => logs::accounts::delete::handle(scope, frame, before, civilization).await,
        ClientRequest::LogsToolsDelete(frame) => logs::tools::delete::handle(scope, frame, before, civilization).await,
        ClientRequest::LogsAgentsDelete(frame) => logs::agents::delete::handle(scope, frame, before, civilization).await,
        ClientRequest::LogsSize(frame) => logs::size::handle(scope, frame, civilization).await,
        ClientRequest::Invalid(_) => scope.send_response_finish().await,
    }
}
