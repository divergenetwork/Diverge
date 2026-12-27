//! Deploying every dependency, at once: each on record under its
//! owner, the agent's own lazy tools started, the shared lazy tools
//! served idle, the eager tools kept.

use std::collections::HashSet;
use std::sync::Arc;

use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::expose;
use diverge_sdk::civilization::key::exact;
use diverge_sdk::civilization::lifecycle::Cause;
use diverge_sdk::civilization::endpoints::tools::templates::Template;
use diverge_sdk::shared::containers::info;
use diverge_sdk::shared::error::Error;
use futures_util::future;

use super::tool;
use crate::authorizers::{self, Refused};
use crate::containers::answerers::Answerer;
use crate::containers::images;
use crate::containers::eager;
use crate::containers::mcp::{How, Kind as ServedKind};
use crate::containers::{Key, ToolKey};
use crate::civilization::{Civilization, Kind};
use crate::store::agents;
use crate::store::tools::named::Namer;
use crate::store::tools::{self, Tool};
use crate::store::{AgentId, hash, tools_templates};

/// Deploy every template for the agent `answerer` answers for, whose
/// registration it is.
///
/// The rules:
///
/// 1. Every template is checked before anything is recorded or
///    started: one declared twice — one id twice — and one whose
///    image has no document the civilization can read, or an agent's, is
///    refused. So is one whose authorizer may not be named: see
///    [`fit`](authorizers::fit). One declared beside it may be named.
/// 2. In one transaction: every template's body on record, every
///    tool of it under the owner its `scope` names — the agent
///    itself, its agent template, or nobody — made or found made, the
///    agent attached to each as of now, and detached from every tool
///    it no longer declares. With the records written, the agent's
///    setup is past its registration: from here it holds every tool
///    it is served, those just declared among them — see
///    [`Holding`](crate::containers::Holding) — until its start is
///    over, or fails.
/// 3. A lazy tool whose scope is `instance` is the agent's own:
///    every one is deployed now, at once, in a task of its own, waited
///    for (see [`start_all`]), and served to the agent under its
///    template's id once every one is up. One still up is left as it
///    is. A registration cancelled midway
///    orphans none.
/// 4. An eager tool is kept up, its attachments read anew, and its run
///    waited for — live already, or its supervisor's next start up —
///    every one at once, and served the same way.
/// 5. A lazy tool whose scope is `template` is many
///    agents': it is served here, and deployed with every other tool
///    the agent is served as soon as the registration is answered —
///    see [`served`](super::served), which the agent's start runs —
///    its failure failing the start as any other's does.
/// 6. Every tool the agent left is told its attachments changed. It is
///    kept, whether anything has it still or not: declared again, it is
///    the same tool.
///
/// What is deployed here is held and undeployed afterwards as every
/// tool is: an agent that goes on to sit idle may find a tool of its
/// own gone down, and the next message for it brings it back before
/// it is delivered.
///
/// A tool container asking, an agent gone, a store that refuses the
/// records, no provider to run on, a provider that will not run one — every candidate
/// tried — or an eager tool whose start fails, is the error, naming
/// the dependency by its id where there is one; every tool that came
/// up is left to its own holds and its idle clock.
pub async fn deploy(answerer: &Answerer, templates: Vec<Template>) -> Result<(), Error> {
    let Key::Agent(agent) = answerer.key else {
        return Err(error("", "a tool container declares no dependencies"));
    };
    let creator = answerer.stamp.sender();
    let civilization = &answerer.civilization;
    let row = {
        let mut conn = civilization.store.acquire().await.map_err(|failure| error("", &failure.to_string()))?;
        agents::by_id(&mut conn, agent, false).await.map_err(|failure| error("", &failure.to_string()))?
    };
    if row.is_none() {
        return Err(error("", "the agent is gone"));
    }
    let mut declared = Vec::with_capacity(templates.len());
    let mut ids = HashSet::new();
    for template in templates {
        let template_id = hash::template_id(&template.hashed()).map_err(|failure| error("", &failure.to_string()))?;
        if !ids.insert(template_id.clone()) {
            return Err(error(&template_id, "declared twice"));
        }
        declared.push((template_id, template));
    }
    // Every dependency's image has a document, found as
    // `images::document` finds it and left on record: asked of all of
    // them at once, since no one's answer bears on another's. The
    // first, in the order declared, that has none, or whose document
    // will not do, refuses the declaration before anything is
    // recorded or started.
    let documents = future::join_all(declared.iter().map(|(_, template)| images::document(civilization, &template.image))).await;
    let mut held = Vec::with_capacity(declared.len());
    for ((template_id, template), document) in declared.into_iter().zip(documents) {
        let document = match document {
            Ok(Ok(document)) => document,
            Ok(Err(reason)) => return Err(error(&template_id, &reason)),
            Err(failure) => return Err(error(&template_id, &failure.to_string())),
        };
        let document = match holds(&template, document) {
            Ok(document) => document,
            Err(reason) => return Err(error(&template_id, &reason)),
        };
        held.push((template_id, template, document));
    }
    // Every declared tool's authorizer is one that may be named: also
    // asked of all at once, before anything is recorded.
    let beside: Vec<(String, Template)> = held.iter().map(|(template_id, template, _)| (template_id.clone(), template.clone())).collect();
    let fits = future::join_all(beside.iter().map(|(_, template)| authorizers::fit(civilization, &template.authorizer, &beside))).await;
    for ((template_id, _), fit) in beside.iter().zip(fits) {
        match fit {
            Ok(Ok(())) => {}
            Ok(Err(refused)) => return Err(error(template_id, &unnameable(refused))),
            Err(failure) => return Err(error(template_id, &failure.to_string())),
        }
    }
    let declared = held;
    let (tools, left, named) = record(civilization, agent, &creator, &declared)
        .await
        .map_err(|reason| error("", &reason))?;
    // The attachments are written: what the declared tools expose is
    // wanted from now, and what a tool left undeclared exposed is
    // not. Made so before anything is started: what was left is ended
    // first, so a tool declared at the place of one left has it. A
    // declared tool with an exposure that is not open has failed, as
    // one that does not start has, and refuses the registration.
    crate::exposures::sync(civilization).await;
    // A tool that came to be named an authorizer is held from now.
    for tool in named {
        eager::held(civilization, tool, Cause::Authorizer).await;
    }
    for tool in &tools {
        if let Err(why) = civilization.exposures.green(tool.id).await {
            return Err(error(&tool.template, &why));
        }
    }
    // Rule 2: past the registration, the agent holds its tools.
    let keys: Vec<ToolKey> = tools.iter().map(|tool| tool.id).collect();
    answerer.holding.begin(civilization, &answerer.served, &keys).await;
    let own: Vec<Tool> = tools.iter().filter(|tool| tool.own()).cloned().collect();
    match tokio::spawn(start_all(Arc::clone(civilization), own)).await {
        Ok(Ok(())) => {}
        Ok(Err((template_id, reason))) => return Err(error(&template_id, &reason)),
        Err(failure) => return Err(error("", &failure.to_string())),
    }
    // Rule 4: each told to read its attachments, then every one
    // waited for at once; the first that is not up, in the order
    // declared, is the error.
    let eager: Vec<&Tool> = tools.iter().filter(|tool| tool.is_eager()).collect();
    for tool in &eager {
        eager::held(civilization, tool.id, Cause::Registration).await;
    }
    let up = future::join_all(eager.iter().map(|tool| eager::up(civilization, tool.id))).await;
    if let Some((tool, reason)) = eager.iter().zip(up).find_map(|(tool, up)| up.err().map(|reason| (tool, reason))) {
        return Err(error(&tool.template, &reason));
    }
    let kept: Vec<ToolKey> = eager.iter().map(|tool| tool.id).collect();
    // Rule 6.
    for id in left {
        eager::held(civilization, id, Cause::Attachment).await;
    }
    *answerer.kept.lock().await = Some(kept);
    // Served as declared: the agent's own lazy tools were deployed
    // above, its eager ones are up, and a lazy tool it shares is
    // deployed by the agent's start as soon as this is answered. What
    // an earlier registration of this run declared and this one does
    // not is declared no more; what the agent's record lists stays.
    // In the order the agent came to have them, whichever way: a
    // tool its record lists and one its program declares take their
    // numbers, where they share a name, in the same order at every
    // run.
    let order: Vec<ToolKey> = {
        let mut conn = civilization.store.acquire().await.map_err(|failure| error("", &failure.to_string()))?;
        let holds = tools::holds::of_agent(&mut conn, agent).await.map_err(|failure| error("", &failure.to_string()))?;
        holds.into_iter().map(|hold| hold.tool).collect()
    };
    let mut served = answerer.served.lock().await;
    served.undeclare_except(&keys);
    for tool in &tools {
        served.insert(tool.id, &tool.template, ServedKind::of(tool), How::Declared);
    }
    served.arrange(&order);
    civilization.live.changed(Kind::Tools);
    Ok(())
}

/// Whether a declaration is one the civilization deploys, by its image's
/// document: the image's own, a tool's, where it is. The
/// rules, in order:
///
/// 1. **The image is a tool's.** An agent's image is no dependency.
///    Any tool's image is one, whether a tool template of it was
///    made by hand already or not: the declaration and the template
///    made by hand are the one template.
/// 2. **What the image needs and what the declaration adds is a
///    limit**: neither sum is past what one can say.
/// 3. **A tool that is one for each agent names no path.** Where the
///    image's scope is `instance`, no exposure of the template names a
///    `path`: rule 3 of [`expose`](diverge_sdk::civilization::expose). It
///    may name a provider.
/// 4. **What is exposed is there.** Every exposure of the template is
///    of a door the image's document states, its `frontend` or its
///    `api`: rule 10 of [`expose`](diverge_sdk::civilization::expose).
///
/// The reason it is not, in a sentence.
pub fn holds(template: &Template, document: info::Document) -> Result<info::Tool, String> {
    // Rule 1.
    let document = match document {
        info::Document::Tool(document) => document,
        info::Document::Agent(_) => return Err("the image's document is an agent's, and a tool is made from a tool's image".to_string()),
    };
    // Rule 2.
    document.memory.checked_add(template.extra_memory).ok_or("the image's memory and the template's extra_memory are together more than a limit can be")?;
    document.disk.checked_add(template.extra_disk).ok_or("the image's disk and the template's extra_disk are together more than a limit can be")?;
    // Rule 3.
    if document.scope == info::Scope::Instance && template.expose.iter().any(|entry| entry.path.is_some()) {
        return Err("the image's tool is one for each agent, so its template can name no path for what it exposes".to_string());
    }
    // Rule 4.
    for entry in &template.expose {
        let (there, called) = match entry.door {
            expose::Door::Frontend => (document.frontend, "frontend"),
            expose::Door::Api => (document.api, "API"),
        };
        if !there {
            return Err(format!("the template exposes the tool's {called}, and the image has none"));
        }
    }
    Ok(document)
}

/// Every lazy tool of the agent's own deployed at once, all in the one
/// task; one still up is left as it is. The first that could not be
/// deployed, in the order declared, is the error — its template's id
/// and the reason.
async fn start_all(civilization: Arc<Civilization>, own: Vec<Tool>) -> Result<(), (String, String)> {
    let started = future::join_all(own.iter().map(|one| async {
        let outcome = tool(&civilization, one, Cause::Registration).await;
        (one.template.clone(), outcome.map(|_| ()).map_err(|error| error.to_string()))
    }))
    .await;
    match started.into_iter().find_map(|(template_id, outcome)| outcome.err().map(|reason| (template_id, reason))) {
        Some(failed) => Err(failed),
        None => Ok(()),
    }
}

/// Every declared template on record — its body, and its tool under
/// the agent's owner, made by this registration or found made — the
/// agent attached to each, as of now, and detached from every tool it
/// did not declare this time, in one transaction. The tools, in the
/// order declared, and the tools left. The reason the store
/// refused, in a sentence.
///
/// What a template exposes is checked in
/// that transaction, before the template is written, since no create
/// ever checked it. The rules:
///
/// 1. No authorizer is asked: whoever was authorized to make the agent
///    answers for what its image declares.
/// 2. The first that does not hold refuses the whole registration,
///    and nothing is written.
/// 3. No exposure of a declared tool's is at the place of another
///    exposure of the civilization's: [`conflicts`](crate::exposures::conflicts),
///    which refuses the whole registration too.
/// 4. Each template's authorizer is named, as a template's made by hand
///    is: see [`name`](authorizers::name). None is a tool the agent owns,
///    nor is under one: see [`owned`](authorizers::owned).
async fn record(
    civilization: &Civilization,
    agent: AgentId,
    creator: &Creator,
    declared: &[(String, Template, info::Tool)],
) -> Result<(Vec<Tool>, Vec<ToolKey>, Vec<ToolKey>), String> {
    let mut tx = civilization.store.begin().await.map_err(|error| error.to_string())?;
    // Every template's lock first, in the one order whoever takes
    // them: what makes a tool of a template and what removes one are
    // serialized on it, and two registrations declaring the same
    // templates in different orders never wait on each other.
    // The template each one's authorizer is of is among them, since
    // naming a tool takes its lock too.
    let locked: Vec<String> = declared
        .iter()
        .flat_map(|(template_id, template, _)| [Some(template_id.clone()), template.authorizer.tool().map(|tool| tool.template)])
        .flatten()
        .collect();
    tools::lock_all(&mut tx, &locked).await.map_err(|error| error.to_string())?;
    let mut held = Vec::with_capacity(declared.len());
    for (template_id, template, _) in declared {
        let refused = |why: &str| format!("the dependency {}: {why}", short(template_id));
        // What it exposes is a list of exposures as any is held to.
        if let Some(why) = crate::exposures::check(&mut tx, &template.expose).await.map_err(|error| error.to_string())? {
            return Err(refused(&why));
        }
    }
    // A template the civilization has none of is made by the declaration,
    // the agent its maker; one it has is left as it is, and one that
    // was deleted is there again.
    for (template_id, template, _) in declared {
        tools_templates::create(
            &mut tx,
            &tools_templates::New {
                id: template_id.clone(),
                template: template.clone(),
                creator: creator.clone(),
            },
        )
        .await
        .map_err(|error| error.to_string())?;
    }
    // Rule 4, with every declared template on record.
    let own = {
        let agent = agents::by_id(&mut tx, agent, false).await.map_err(|error| error.to_string())?.ok_or("the agent is gone")?;
        exact::Agent { template: agent.template, index: agent.index }
    };
    let mut named = Vec::new();
    for (template_id, template, _) in declared {
        let refused = |why: &str| format!("the dependency {}: {why}", short(template_id));
        if authorizers::owned(&mut tx, &template.authorizer, &own).await.map_err(|error| error.to_string())? {
            return Err(refused("its authorizer is a tool of the agent's own, or is itself authorized by one"));
        }
        match authorizers::name(&mut tx, Namer::ToolTemplate(template_id), &template.authorizer, creator).await.map_err(|error| error.to_string())? {
            Ok(changed) => named.extend(changed),
            Err(why) => return Err(refused(&unnameable(why))),
        }
    }
    for (template_id, _, document) in declared {
        // How far the tool is shared is its image's to say.
        let scope = document.scope;
        let (tool, _) = tools::find_or_create(
            &mut tx,
            &tools::Had {
                template: template_id,
                scope,
                agent: Some(agent),
                creator,
            },
        )
        .await
        .map_err(|error| error.to_string())?;
        tools::holds::declare(&mut tx, tool.id, agent)
            .await
            .map_err(|error| error.to_string())?;
        held.push(tool);
    }
    let tools = held;
    let ids: Vec<ToolKey> = tools.iter().map(|tool| tool.id).collect();
    let left = tools::holds::undeclare_except(&mut tx, agent, &ids)
        .await
        .map_err(|error| error.to_string())?;
    // Rule 3: judged with the holds as this registration leaves
    // them, so a tool it left holds no place against one it declared.
    let keys: Vec<ToolKey> = ids.clone();
    if let Some(why) = crate::exposures::conflicts(&mut tx, &keys).await.map_err(|error| error.to_string())? {
        return Err(why);
    }
    tx.commit().await.map_err(|error| error.to_string())?;
    Ok((tools, left, named))
}

/// Why a declared tool's authorizer may not be named, in a sentence.
fn unnameable(refused: Refused) -> String {
    match refused {
        Refused::NotFound => "its authorizer is not there".to_string(),
        Refused::Error(why) => why,
    }
}

/// The first eight characters of a template id: what an error names
/// a tool by that has no name yet, its server never having said one.
pub fn short(template_id: &str) -> String {
    template_id.chars().take(8).collect()
}

/// The run's error, naming the dependency by its template's id.
fn error(template_id: &str, reason: &str) -> Error {
    Error(serde_json::json!({
        "kind": "dependency",
        "dependency": template_id,
        "error": reason,
    }))
}
