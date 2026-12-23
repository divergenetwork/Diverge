//! What a tool another civilization runs asks the agent a connect is held
//! for, served.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::agents::message::server::response::Frame;
use diverge_sdk::civilization::endpoints::tools::connect::client::execute::{Answers, Ask, Asks};
use diverge_sdk::civilization::endpoints::tools::connect::server::channel_request;
use diverge_sdk::shared::containers::info::Document;
use tokio::sync::watch;

use super::sink::Sink;
use crate::containers::connects::AgentConnect;
use crate::containers::{Arrival, Target, ToolRun};
use crate::civilization::Civilization;
use crate::serve::reply;
use crate::store::{self, agents, agents_templates, image_info, tools};

/// Take everything the other civilization asks on `connect`, the connect
/// held for one agent on the tool `run` is, until the connect ends:
/// the connect's reader. The rules:
///
/// 1. **Taken as it comes.** Each ask is taken at once and answered on
///    a task of its own, so the next — a cancel among them — is never
///    held behind it: the other civilization sends one only once the last
///    was taken.
/// 2. **For this connect's agent.** A message that names any other
///    agent is answered `NotConnected` and reaches nobody.
/// 3. **Given its place as it is read.** A message is stamped into the
///    agent's order here, before the next ask is taken, as a request
///    read off a socket is — rule 1 of
///    [`Arrivals`](crate::containers::Arrivals). So what the tool sent
///    in an order is taken in that order.
/// 4. **A message counts nothing here.** What holds the tool while
///    it waits is its own request on its civilization; what holds it once
///    the message is on its way into the agent is the agent, which
///    holds its tools from there.
/// 5. **A cancel is of the watch.** It tells the message's task, by
///    the message's id, and is answered with a bare finish. A message
///    not yet admitted is admitted all the same: nothing takes one
///    back.
pub async fn attend(civilization: Arc<Civilization>, run: Arc<ToolRun>, connect: Arc<AgentConnect>, mut asks: Asks) {
    let answers = asks.answers();
    while let Some(ask) = asks.next().await {
        match ask {
            Ask::Message { channel, message } => {
                // Rule 2.
                if message.agent != connect.named {
                    let answers = answers.clone();
                    tokio::spawn(async move {
                        let _ = answers.send(channel, &Frame::NotConnected).await;
                        answers.finish(channel).await;
                    });
                    continue;
                }
                // Rule 3.
                let arrival = civilization.live.arrivals.known(Target::Agent(connect.agent)).await;
                let (cancel, cancelled) = watch::channel(false);
                connect.messages.lock().await.insert(message.id.clone(), cancel);
                let task = tokio::spawn(answer(Arc::clone(&civilization), Arc::clone(&run), Arc::clone(&connect), answers.clone(), channel, message, arrival, cancelled));
                let mut tasks = connect.tasks.lock().await;
                tasks.retain(|task| !task.is_finished());
                tasks.push(task.abort_handle());
                // A connect that ended meanwhile has ended its tasks
                // already: this one with them.
                if connect.is_over() {
                    task.abort();
                }
            }
            // Rule 5.
            Ask::MessageCancel { channel, cancel } => {
                if let Some(told) = connect.messages.lock().await.get(&cancel.id) {
                    told.send_replace(true);
                }
                let answers = answers.clone();
                tokio::spawn(async move { answers.finish(channel).await });
            }
        }
    }
}

/// One message answered on its channel, and the channel finished.
#[allow(clippy::too_many_arguments)]
async fn answer(
    civilization: Arc<Civilization>,
    run: Arc<ToolRun>,
    connect: Arc<AgentConnect>,
    answers: Answers,
    channel: u32,
    message: channel_request::Message,
    arrival: Arrival,
    cancelled: watch::Receiver<bool>,
) {
    let id = message.id.clone();
    let sink = Sink::Channel { answers: &answers, channel, cancelled };
    serve(&civilization, &run, &connect, &sink, message, arrival).await;
    answers.finish(channel).await;
    connect.messages.lock().await.remove(&id);
}

/// Serve one message the tool sent the connect's agent, as a message
/// request for that agent is served — [`admitted`](super::admitted) —
/// with what a request's lookups give read here instead. The rules:
///
/// 1. **No grant is judged.** The connect held for the agent is what
///    allows the tool to ask it: so the agent's hold on the tool is
///    read again, and one that is gone — the tool unlisted since — is
///    `NotConnected`.
/// 2. **The agent, by its row's id.** The connect is one agent's, so
///    nothing is looked up by name: an agent that is gone is the
///    error.
/// 3. **The sender is the tool**, as this civilization names it: by its
///    template and the civilization it is on.
/// 4. **It leaves the order before anything is answered**, where it
///    is refused: rule 6 of [`Arrivals`](crate::containers::Arrivals).
async fn serve(civilization: &Arc<Civilization>, run: &Arc<ToolRun>, connect: &Arc<AgentConnect>, sink: &Sink<'_>, message: channel_request::Message, mut arrival: Arrival) {
    let (agent, document) = match found(civilization, run, connect).await {
        Ok(Some(found)) => found,
        Ok(None) => {
            // Rules 1 and 4.
            arrival.leave().await;
            return sink.send(&Frame::NotConnected).await;
        }
        Err(error) => {
            arrival.leave().await;
            return sink.send(&Frame::Error(reply::failure(&error))).await;
        }
    };
    let Some(agent) = agent else {
        // Rules 2 and 4.
        arrival.leave().await;
        return sink.send(&Frame::Error(reply::failure(&"the agent the connect is held for is none the civilization has"))).await;
    };
    // Rule 3.
    super::admitted(sink, civilization, agent, run.sender.clone(), document, message.message, message.watch, arrival).await;
}

/// Rules 1 and 2 of [`serve`]: `None` where the agent holds the tool
/// no more; else the agent's row, if it is there, and the document on
/// record for its template's image.
async fn found(civilization: &Civilization, run: &ToolRun, connect: &AgentConnect) -> Result<Option<(Option<agents::Agent>, Option<Document>)>, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    if !tools::holds::of(&mut conn, run.id, connect.agent).await?.is_some_and(|hold| hold.listed) {
        return Ok(None);
    }
    let Some(agent) = agents::by_id(&mut conn, connect.agent, false).await? else {
        return Ok(Some((None, None)));
    };
    let document = match agents_templates::by_id(&mut conn, &agent.template, false).await? {
        Some(record) => image_info::by_digest(&mut conn, &record.template.image.digest).await?,
        None => None,
    };
    Ok(Some((Some(agent), document)))
}
