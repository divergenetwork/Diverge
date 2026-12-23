//! Serving a tool to a client or another civilization: the scope the tool's
//! MCP exchanges are answered on, and the holds asked for on it.

use std::sync::Arc;

use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::endpoints::tools::connect::client::channel_request;
use diverge_sdk::civilization::endpoints::tools::connect::client::request;
use diverge_sdk::civilization::endpoints::tools::connect::server::channel_response::hold;
use diverge_sdk::civilization::endpoints::tools::connect::server::response::Frame;
use diverge_sdk::civilization::grant::tools::Over;
use diverge_sdk::civilization::lifecycle::Cause;
use diverge_sdk::civilization::reference;
use diverge_sdk::civilization::tool_log::{self as log, Item};
use diverge_sdk::shared::error::Error;
use diverge_sdk::shared::mcp::attestation::Caller;
use diverge_sdk::shared::mcp::{self, attest_request};
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::encode::{Encode, Writer};
use diverge_sdk::wire::frame::client::ClientFrame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;
use futures_util::StreamExt as _;
use rmcp::model::{ErrorData, GetMeta as _};
use tokio::task::JoinSet;

use super::{reaches, resolve};
use crate::containers::lifecycle::{Answer, Ask, End};
use crate::containers::{self, AskError, Guard, StartError, ToolKey, ToolRun, tool_log};
use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;

/// Answer the connect, serve its channels until the client
/// disconnects, then finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let scope = Arc::new(scope);
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// `Forbidden` with no `connect` grant at all; `NotFound`; `Forbidden`
/// for a tool the grants do not reach — another civilization's tool is never
/// found, so none is ever served onward from here: one further away is
/// reached by the route its listing names, the connect relayed to the
/// civilization that runs it; the scope counted on the tool; the container
/// started, or touched if it runs, which failing is the `Error`; else
/// exactly one `Connected`, telling the tool's image, its template and
/// its server's name for the other civilization to attest and name it with;
/// and then the scope open until the client disconnects or its
/// connection ends. Every channel the client opens is one of the five
/// MCP exchanges, a hold, or the disconnect; a channel request that
/// does not decode is finished with nothing. At the scope's end its
/// tasks are ended, every hold on it among them, and the scope has
/// the tool no more.
///
/// # The scope is the tool's, and no run's
///
/// 1. **It outlives the tool's runs.** A tool that stops while the
///    scope is open — idle, or its container ended — leaves the scope
///    open, and the next exchange on it finds the tool's run of that
///    moment, or starts one: see [`put`].
/// 2. **It holds no lazy tool.** An open scope does not keep a tool
///    running: a hold asked for on it does — see [`held`] — and an
///    exchange in flight on it. A tool nothing holds is stopped by its
///    idle clock with the scope still open.
/// 3. **It holds an eager tool, as an agent that has it does.** An
///    eager tool a scope is open on is attached to — rule 8 of
///    [`idle_tool`](containers::idle_tool) — and kept by its
///    supervisor for as long as any scope is open on it: read when the
///    scope opens, since the start it asks for reads who has the tool
///    anew, and again when the scope ends. See
///    [`eager::held`](containers::eager::held).
/// 4. **Opening it starts the tool.** What `Connected` tells — the
///    image the container was made from, and the name its server
///    gives itself — is a run's to tell, so the tool is started for
///    the open where it is down, its cause `connect`, as a use and not
///    as a hold.
///
/// # The scope's count on the tool
///
/// 1. **A connect makes no tool, and reaches only one that is
///    nobody's.** The tool is the one of the template named that is
///    nobody's in particular, which an agent declares or lists, or
///    another connect keeps: a template with no such tool is
///    `NotFound`, one whose tools are each one agent's own among
///    them.
/// 1b. **Only a client.** An account, or an administrator. An agent's
///    container and a tool's are `Forbidden`.
/// 1c. **For an attached agent.** The request's `agent` is one the
///    caller holds — see
///    [`accounts agents`](diverge_sdk::civilization::endpoints::accounts::agents)
///    — with this tool attached, checked under the template's lock
///    that a detach and a delete take too. Any other is `NotAttached`.
/// 1d. **The agent it is for.** The caller every exchange is stamped
///    with carries the agent, and from its `Connected` to its end the
///    scope is the one the tool's messages to that account's agent are
///    put on — see [`Attended`](containers::Attended) — and each hold
///    asked for on it is counted there while it holds.
/// 1e. **Ended from outside.** A detach of the tool from that agent, a
///    delete of the agent or its lease running out ends the scope, as
///    a disconnect does: every exchange and hold on it ends, and a
///    message in flight over it is its sender's error.
/// 2. **Counted before it is started.** The scope is counted on the
///    tool under its template's lock, with the tool's row read again
///    there: from then the tool is had, by this scope, and a removal
///    of the last agent that has it leaves the tool. A tool removed
///    before the lock was taken is `NotFound`, and nothing is started.
/// 3. **Counted out at the scope's end, and the tool looked at.** The
///    count is let go when the scope ends, however it ends, and the
///    tool is removed then if nothing has it any more: see
///    [`reap`](containers::reap).
///
/// # Who is calling
///
/// Every exchange is put to the tool stamped with the caller as this
/// civilization authorized the connection — an account by the identity its
/// handshake established and the agent it holds that the connect is
/// for, and nothing the client said of itself, in place of anything
/// the client stamped — and answered by the tool's server
/// on a task of its own, each answer attested as this civilization's own
/// tool, in place of anything the tool's server put.
async fn serve(scope: &Arc<ScopeHandle>, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<(), store::Error> {
    // Rule 1b: only a client connects.
    if matches!(who, Who::Container(_)) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who.clone()).await? else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    if !judge::tools::holds(&standing, Over::Connect) {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    let sender = Arc::new(standing.creator.clone());
    // Rule 1.
    let named = reference::Tool { template: frame.template.clone(), owner: reference::Owner::Template };
    let Some((tool, _)) = resolve(&mut conn, civilization, &named, false).await? else {
        reply::reply(scope, &Frame::NotFound).await;
        return Ok(());
    };
    let reached = reaches(&mut conn, civilization, &standing, Over::Connect, &tool).await?;
    drop(conn);
    if !reached {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    }
    scope.allowed().await;
    // The client is attested by the identity its handshake
    // established, with a scope id minted fresh, so one connect scope
    // is one MCP session in each run of the tool it is served by, and
    // the agent the connect is for: see [`files::caller`].
    let Some(identity) = standing.identity.clone() else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    let agent = frame.agent;
    let caller = Arc::new(Caller::Client { identity: identity.clone(), scope: uuid::Uuid::new_v4().to_string(), agent: Some(agent.clone()) });
    let template = tool.template.clone();
    // Rule 2.
    let counted = {
        let mut tx = civilization.store.begin().await?;
        store::tools::lock(&mut tx, &template).await?;
        if store::tools::by_id(&mut tx, tool.id, false).await?.is_none() {
            reply::reply(scope, &Frame::NotFound).await;
            return Ok(());
        }
        // Rule 1c: under the lock a detach and a delete take too.
        if !store::accounts_agents::attached(&mut tx, &identity, &agent, tool.id).await? {
            reply::reply(scope, &Frame::NotAttached).await;
            return Ok(());
        }
        let counted = civilization.live.connect_tool(tool.id).await;
        tx.commit().await?;
        counted
    };
    // From here the scope's end is the one place it leaves the tool:
    // the count let go, the tool looked at, an eager tool read anew.
    let scoped = Scoped { civilization: Arc::clone(civilization), tool: tool.id, caller: Arc::clone(&caller), template: template.clone(), counted: Some(counted) };
    // The scope's rules 3 and 4: an eager tool's start reads the
    // scope's count as an attachment.
    let run = match containers::use_tool(civilization, tool.id, Cause::Connect).await {
        Ok(run) => run,
        Err(error) => {
            // Rule 3.
            scoped.close().await;
            reply::reply(scope, &Frame::Error(start_failure(&error))).await;
            return Ok(());
        }
    };
    reply::reply(
        scope,
        &Frame::Connected {
            image: run.attestation.image().clone(),
            template,
            name: run.name.clone(),
        },
    )
    .await;
    // The scope's rule 1: nothing of that run is kept.
    drop(run);
    // Rule 1d: from its `Connected` on. The tool's holds are there
    // while the scope is counted in them.
    let id = match &*caller {
        Caller::Client { scope: id, .. } => id.clone(),
        _ => String::new(),
    };
    let attendance = civilization.live.holds(tool.id).await.attended.attend(&identity, &agent, id, scope).await;
    // The agent is connected to the tool from now: every list of the
    // agents accounts hold is told, where it was not before.
    if attendance.first {
        civilization.live.changed(Kind::AccountsAgents);
    }
    let mut end = attendance.end;
    let mut tasks = JoinSet::new();
    loop {
        tokio::select! {
            // Rule 1e: a detach, a delete or a lease run out ends it.
            changed = end.changed() => {
                if changed.is_err() || *end.borrow() {
                    break;
                }
            }
            request = scope.recv_channel_request() => {
                let Some(bytes) = request else {
                    break;
                };
                let Ok(ClientFrame::ChannelRequest { channel, payload, .. }) = ClientFrame::decode(&bytes) else {
                    continue;
                };
                match channel_request::Frame::decode(payload) {
                    Ok(channel_request::Frame::Disconnect) => break,
                    Ok(ask) => {
                        tasks.spawn(answer(Arc::clone(civilization), Arc::clone(scope), tool.id, Arc::clone(&caller), Arc::clone(&sender), Arc::clone(&attendance.holds), channel, ask));
                    }
                    Err(_) => scope.send_channel_response_finish(channel).await,
                }
            }
            // Every answered channel reaped as it ends, so the set
            // holds only those still open.
            Some(_) = tasks.join_next(), if !tasks.is_empty() => {}
        }
    }
    // Every exchange and every hold ended, and waited for, before the
    // session goes: none is left to use it again after, and no hold
    // outlives the scope.
    tasks.abort_all();
    while tasks.join_next().await.is_some() {}
    scoped.close().await;
    Ok(())
}

/// The wire's error for a tool that could not be started: what a
/// provider's capabilities exclude, an image with no source, or the
/// failure in the civilization's own words.
fn start_failure(error: &StartError) -> Error {
    match (error.unsupported(), error.no_source()) {
        (Some(what), _) => reply::unsupported(what),
        (None, Some(what)) => reply::no_source(what),
        (None, None) => reply::failure(error),
    }
}

/// What one connect scope has of the tool from its count on: that
/// count, and its MCP session — the one its fresh caller names — in
/// whichever run is live. Let go once, as the scope ends:
/// [`close`](Scoped::close) on the way out, or the drop however else
/// it ends.
struct Scoped {
    /// The civilization.
    civilization: Arc<Civilization>,
    /// The tool.
    tool: ToolKey,
    /// The scope's caller: its session's name.
    caller: Arc<Caller>,
    /// The tool's template, by id: what its removal is looked for
    /// under once the count is let go.
    template: String,
    /// The count on the tool, until it is let go.
    counted: Option<Guard>,
}

impl Scoped {
    /// The scope is over: [`closed`] in a task of its own, waited for,
    /// so a caller cancelled meanwhile tears nothing.
    async fn close(mut self) {
        if let Some(counted) = self.counted.take() {
            let _ = tokio::spawn(closed(Arc::clone(&self.civilization), self.tool, Arc::clone(&self.caller), self.template.clone(), counted)).await;
        }
    }
}

impl Drop for Scoped {
    fn drop(&mut self) {
        let Some(counted) = self.counted.take() else {
            return;
        };
        if let Ok(runtime) = tokio::runtime::Handle::try_current() {
            runtime.spawn(closed(Arc::clone(&self.civilization), self.tool, Arc::clone(&self.caller), self.template.clone(), counted));
        }
    }
}

/// The connect scope's end in the tool, the one place it is. In
/// order:
///
/// 1. **Asked nothing more.** A scope held for an account's agent is
///    the one the tool's messages to that agent are put on no longer.
/// 2. **Its session closed** in the run live now, if there is one, on
///    a task of its own that the teardown does not wait for
///    ([`close_session`](tool_log::close_session)), and forgotten on
///    that run — its key out of the run's sessions, its notifications
///    reader ended. A run that ended earlier took the scope's session
///    in it along. An agent's session is not the scope's: it is the
///    one the agent's own calls into the tool ride, which ends with
///    the agent and not with a connect of its, so a scope an agent's
///    container opened closes no session.
/// 3. **Its count let go**, after which the tool is removed if nothing
///    has it any more: rule 3 of [`serve`]'s count.
/// 4. **An eager tool read anew**: one that this was the last to have
///    is kept no more, and left to its idle clock.
/// 5. **The tool's holds forgotten** where they hold nothing more.
async fn closed(civilization: Arc<Civilization>, tool: ToolKey, caller: Arc<Caller>, template: String, counted: Guard) {
    // Rule 1.
    if let Caller::Client { identity, scope: id, agent: Some(agent) } = &*caller {
        // The agent connected to the tool no more, where this was the
        // last: every list of the agents accounts hold is told.
        if civilization.live.holds(tool).await.attended.leave(identity, agent, id).await {
            civilization.live.changed(Kind::AccountsAgents);
        }
    }
    // Rule 2.
    if !matches!(*caller, Caller::Agent(_))
        && let Some(run) = civilization.live.tool_run(tool).await
    {
        tool_log::close_session(&run, &caller);
        tool_log::end_session(&run, &caller).await;
    }
    // Rule 3.
    drop(counted);
    containers::reap_now(&civilization, std::slice::from_ref(&template)).await;
    // Rule 4.
    containers::eager::detached(&civilization, tool).await;
    // Rule 5.
    civilization.live.release_holds(tool).await;
}

/// Resolves when the run has ended, or its word is gone.
async fn over(ended: &mut tokio::sync::watch::Receiver<bool>) {
    while !*ended.borrow_and_update() {
        if ended.changed().await.is_err() {
            return;
        }
    }
}

/// One hold a connect asked for, counted on the tool: the count an
/// agent of this civilization's takes on a tool it is served while it holds
/// its tools — rule 1 of [`idle_tool`](containers::idle_tool) — and
/// so honoured by the same idle clock. The rules:
///
/// 1. **It cannot outlive its channel.** It lives in the one task
///    that answers the hold's channel, and is let go when that task
///    ends, however it ends: the cancel, the run's end, the scope's
///    end, which aborts the task.
/// 2. **Let go as an agent lets go.** The count is dropped, the run
///    live then is used as of that moment, so its idle clock counts
///    from there, and the tool's holds are forgotten where they hold
///    nothing more — what
///    [`Holding`](containers::Holding) does when an agent holds its
///    tools no more. A drop cannot wait, so that is a task of its own.
struct Held {
    /// The civilization.
    civilization: Arc<Civilization>,
    /// The tool held.
    tool: ToolKey,
    /// The count, until it is let go.
    count: Option<Guard>,
}

impl Held {
    /// The tool held from now on, whether or not it runs.
    async fn take(civilization: &Arc<Civilization>, tool: ToolKey) -> Held {
        Held { civilization: Arc::clone(civilization), tool, count: Some(civilization.live.hold_agent(tool).await) }
    }
}

impl Drop for Held {
    fn drop(&mut self) {
        // Rule 2: the count is out before the entry is looked at.
        drop(self.count.take());
        if let Ok(runtime) = tokio::runtime::Handle::try_current() {
            let (civilization, tool) = (Arc::clone(&self.civilization), self.tool);
            runtime.spawn(async move {
                if let Some(run) = civilization.live.tool_run(tool).await {
                    run.touch();
                }
                civilization.live.release_holds(tool).await;
            });
        }
    }
}

/// One hold, served on its channel: see
/// [`Hold`](channel_request::Frame::Hold). The rules:
///
/// 1. **Counted before the tool is started**, as an agent counts
///    itself in before the tools it is served are deployed: the tool
///    is held from the ask, so an idle clock that is running out does
///    not stop what the hold is about to use.
/// 2. **Started if it is down**, its cause `connect`, and `Held`
///    answered once it runs. A tool that cannot be started is the
///    `Error`, nothing held, and the finish.
/// 3. **A cancel while it starts lets it go at once.** The start goes
///    on by itself, in its own task, and the tool it brings up is
///    left to its idle clock.
/// 4. **Held until its cancel, the scope's end, or that run's end.**
///    A run that ends under the hold ends the hold, by this civilization's
///    own word: the hold said the tool runs, and it runs no more.
///    Whoever still wants it held asks again, at once, which starts
///    it — so a tool held from another civilization comes back as one held
///    by an agent of this civilization's does, and a start that fails is
///    told to whoever asked.
/// 5. **The finish is sent however it ends.** One sent for a channel
///    the client cancelled sends nothing, and is what lets the
///    channel's room go.
async fn held(civilization: &Arc<Civilization>, scope: &ScopeHandle, tool: ToolKey, holds: &Arc<containers::Inflight>, channel: u32) {
    // Rule 1, counted on the connect's own entry too, so a detach or a
    // delete of its agent is refused while it holds.
    let held = Held::take(civilization, tool).await;
    let _holding = holds.enter();
    // Rules 2 and 3.
    let started = tokio::select! {
        started = containers::use_tool(civilization, tool, Cause::Connect) => Some(started),
        () = scope.cancelled(channel) => None,
    };
    match started {
        Some(Ok(run)) => {
            send(scope, channel, &hold::Frame::Held).await;
            // Rule 4.
            let mut ended = run.ended.subscribe();
            tokio::select! {
                () = scope.cancelled(channel) => {}
                () = over(&mut ended) => {}
            }
        }
        Some(Err(error)) => send(scope, channel, &hold::Frame::Error(start_failure(&error))).await,
        None => {}
    }
    drop(held);
    // Rule 5.
    scope.send_channel_response_finish(channel).await;
}

/// The tool's notifications, served on their channel as an agent's
/// own relay of its tools' is — see
/// [`notifications`](containers::mcp::notifications). The rules:
///
/// 1. **The live run's, if there is one.** The stream of the run that
///    is up now, each notification attested as this civilization's own
///    tool. A tool that is down has none: the channel is finished at
///    once, with nothing.
/// 2. **Over with that run**, or at the client's cancel of the
///    channel, or the scope's end. A client that wants the next run's
///    opens the channel again once the tool is up.
/// 3. **It starts nothing and holds nothing.** The tool is not
///    started for it, not used by it, and nothing is in flight into
///    the tool for it: an open stream of notifications does not keep
///    a tool up, here as for an agent.
async fn notifications(civilization: &Arc<Civilization>, scope: &ScopeHandle, tool: ToolKey, caller: &Caller, channel: u32) {
    // Rule 1.
    if let Some(run) = civilization.live.tool_run(tool).await {
        containers::tool_log::session(civilization, &run, caller).await;
        match run.handle.notifications(caller).await {
            // Rule 2: the client's cancel of the channel, or the
            // scope over, lets the stream go, which cancels it in the
            // tool.
            Ok(mut stream) => loop {
                let item = tokio::select! {
                    item = stream.next() => item,
                    () = scope.cancelled(channel) => break,
                };
                let Some(item) = item else {
                    break;
                };
                let frame = match item {
                    Ok(mut notification) => {
                        run.attest(notification.get_meta_mut());
                        mcp::notifications::response::Frame::Notification(notification)
                    }
                    Err(error) => mcp::notifications::response::Frame::Error(ErrorData::internal_error(format!("{error:?}"), None)),
                };
                let last = matches!(frame, mcp::notifications::response::Frame::Error(_));
                send(scope, channel, &frame).await;
                if last {
                    break;
                }
            },
            Err(error) => {
                send(scope, channel, &mcp::notifications::response::Frame::Error(ErrorData::internal_error(error, None))).await;
            }
        }
    }
    scope.send_channel_response_finish(channel).await;
}

/// The run an exchange is put to, and the exchange in flight into it
/// from here: the tool's run of the moment, started for the exchange
/// where the tool is down, its cause `connect` — an exchange deploys
/// the tool it is put to, rule 2 of
/// [`idle_tool`](containers::idle_tool). The scope's session is made
/// in that run where it has none there. A tool that cannot be started
/// is the exchange's own error.
async fn put(civilization: &Arc<Civilization>, tool: ToolKey, caller: &Caller) -> Result<(Arc<ToolRun>, Guard), ErrorData> {
    let run = containers::use_tool(civilization, tool, Cause::Connect).await.map_err(|error| ErrorData::internal_error(error.to_string(), None))?;
    run.touch();
    containers::tool_log::session(civilization, &run, caller).await;
    let flying = run.inflight.enter();
    Ok((run, flying))
}

/// One channel, answered. A hold is [`held`]; the notifications, which
/// carry no request, are [`notifications`]; a disconnect and a cancel
/// never reach here, the wire acting on each where it arrives. Each
/// of the four others is put to the tool's run of the moment — see
/// [`put`] — stamped with `caller`, this civilization's word on who is
/// asking, its answer attested as this civilization's own tool, sent as one
/// channel response and the finish. Each is a use of the tool, in
/// flight into it from before it is sent until it is answered. A call
/// and a read are on the graph, each one event from `sender` — the
/// account the connect is served for, as a client — to the tool,
/// however the tool answers; a listing is not.
async fn answer(civilization: Arc<Civilization>, scope: Arc<ScopeHandle>, tool: ToolKey, caller: Arc<Caller>, sender: Arc<Creator>, holds: Arc<containers::Inflight>, channel: u32, ask: channel_request::Frame) {
    match ask {
        // None reaches here: the wire acts on each where it arrives.
        channel_request::Frame::Disconnect | channel_request::Frame::McpNotificationsCancel(_) | channel_request::Frame::HoldCancel(_) => {}
        channel_request::Frame::Hold => held(&civilization, &scope, tool, &holds, channel).await,
        channel_request::Frame::McpNotifications(_) => notifications(&civilization, &scope, tool, &caller, channel).await,
        channel_request::Frame::McpListTools(request) => {
            let frame = match put(&civilization, tool, &caller).await {
                Err(error) => mcp::list_tools::response::Frame::Error(error),
                Ok((run, _flying)) => {
                    let mut params = request.0.unwrap_or_default();
                    attest_request(&mut params, &*caller);
                    match run.handle.list_tools(&caller, Some(params)).await {
                        Ok(mut result) => {
                            for tool in &mut result.tools {
                                run.attest(tool.meta.get_or_insert_default());
                            }
                            mcp::list_tools::response::Frame::Result(result)
                        }
                        Err(error) => mcp::list_tools::response::Frame::Error(ErrorData::internal_error(error.to_string(), None)),
                    }
                }
            };
            respond(&scope, channel, &frame).await;
        }
        channel_request::Frame::McpListResources(request) => {
            let frame = match put(&civilization, tool, &caller).await {
                Err(error) => mcp::list_resources::response::Frame::Error(error),
                Ok((run, _flying)) => {
                    let mut params = request.0.unwrap_or_default();
                    attest_request(&mut params, &*caller);
                    match run.handle.list_resources(&caller, Some(params)).await {
                        Ok(mut result) => {
                            for resource in &mut result.resources {
                                run.attest(resource.meta.get_or_insert_default());
                            }
                            mcp::list_resources::response::Frame::Result(result)
                        }
                        Err(error) => mcp::list_resources::response::Frame::Error(ErrorData::internal_error(error.to_string(), None)),
                    }
                }
            };
            respond(&scope, channel, &frame).await;
        }
        channel_request::Frame::McpCallTool(request) => {
            let frame = match put(&civilization, tool, &caller).await {
                Err(error) => Some(mcp::call_tool::response::Frame::Error(error)),
                // The ask, from its keeping to its answer's, in a task
                // of its own: a scope that ends meanwhile aborts this
                // one, and leaves no ask open on the tool's log.
                Ok((run, flying)) => tokio::spawn(async move {
                    let _flying = flying;
                    let call = log::Call { caller: (*caller).clone(), name: request.0.name.to_string(), arguments: request.0.arguments.clone() };
                    let ask = tool_log::begin(&civilization, &run, Item::Call(call), Ask::Call).await;
                    let mut params = request.0;
                    attest_request(&mut params, &*caller);
                    containers::events::record(&civilization, &sender, &run.sender).await;
                    let answered = match run.handle.call_tool(&caller, params).await {
                        Ok(mut result) => {
                            run.attest(result.meta.get_or_insert_default());
                            Ok(result)
                        }
                        Err(error) => Err(error),
                    };
                    tool_log::end(&civilization, &run, ask, |call| match &answered {
                        Ok(result) => Answer::Kept(Item::CallResult(log::CallResult { call, result: result.clone() })),
                        Err(AskError::Interrupted) => Answer::Interrupted,
                        Err(error) => Answer::Kept(Item::CallError(log::CallError { call, error: tool_log::words(&error.to_string()) })),
                    })
                    .await;
                    match answered {
                        Ok(result) => mcp::call_tool::response::Frame::Result(result),
                        Err(error) => mcp::call_tool::response::Frame::Error(interrupted(error, &run).await),
                    }
                })
                .await
                .ok(),
            };
            if let Some(frame) = frame {
                respond(&scope, channel, &frame).await;
            }
        }
        channel_request::Frame::McpReadResource(request) => {
            let frame = match put(&civilization, tool, &caller).await {
                Err(error) => Some(mcp::read_resource::response::Frame::Error(error)),
                Ok((run, flying)) => tokio::spawn(async move {
                    let _flying = flying;
                    let read = log::Read { caller: (*caller).clone(), uri: request.0.uri.clone() };
                    let ask = tool_log::begin(&civilization, &run, Item::Read(read), Ask::Read).await;
                    let mut params = request.0;
                    attest_request(&mut params, &*caller);
                    containers::events::record(&civilization, &sender, &run.sender).await;
                    let answered = match run.handle.read_resource(&caller, params).await {
                        Ok(mut result) => {
                            run.attest(result.meta.get_or_insert_default());
                            Ok(result)
                        }
                        Err(error) => Err(error),
                    };
                    tool_log::end(&civilization, &run, ask, |read| match &answered {
                        Ok(result) => Answer::Kept(Item::ReadResult(log::ReadResult { read, result: result.clone() })),
                        Err(AskError::Interrupted) => Answer::Interrupted,
                        Err(error) => Answer::Kept(Item::ReadError(log::ReadError { read, error: tool_log::words(&error.to_string()) })),
                    })
                    .await;
                    match answered {
                        Ok(result) => mcp::read_resource::response::Frame::Result(result),
                        Err(error) => mcp::read_resource::response::Frame::Error(interrupted(error, &run).await),
                    }
                })
                .await
                .ok(),
            };
            if let Some(frame) = frame {
                respond(&scope, channel, &frame).await;
            }
        }
    }
}

/// The MCP error the caller of a call or a read that got no answer of
/// the tool's is answered with: an interrupted ask says so, with the
/// run's reason when it is known.
async fn interrupted(error: AskError, run: &ToolRun) -> ErrorData {
    error.to_error_data(run.ending.lock().await.and_then(End::reason))
}

/// One channel response, then the finish: a unary exchange's answer.
async fn respond<F: Encode>(scope: &ScopeHandle, channel: u32, frame: &F) {
    send(scope, channel, frame).await;
    scope.send_channel_response_finish(channel).await;
}

/// One channel response. A frame that will not encode is the one
/// failure with nowhere to go, and is not sent; the finish that every
/// answer ends with is what the client then reads.
async fn send<F: Encode>(scope: &ScopeHandle, channel: u32, frame: &F) {
    let mut bytes = Vec::new();
    if frame.encode(&mut Writer::new(&mut bytes)).is_ok() {
        scope.send_channel_response(channel, &bytes).await;
    }
}
