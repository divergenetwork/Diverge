//! The `relay` member found in a request's bytes: its first ID taken
//! off.

use diverge_sdk::daemon::endpoints::daemons::DaemonId;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::via::Via;
use serde::Deserialize;
use serde_json::Value;

/// The first ID of the relay the request carries, if it carries one,
/// and the request's bytes for the next daemon: the tag kept, the JSON
/// after it read as an object, the first ID taken off `relay` — the
/// rest left as `relay`, or `relay` taken out where none is left — and
/// the object written again. `None` when there is no `relay`, or it is
/// `null` or empty, or the bytes are not a tag and a JSON object at all
/// — which is then the handler's to refuse, as it would have been — or
/// `relay` is not an array of IDs.
pub fn peel(payload: &[u8]) -> Option<(DaemonId, Vec<u8>)> {
    let (tag, rest) = payload.split_first()?;
    let mut body: Value = serde_json::from_slice(rest).ok()?;
    let object = body.as_object_mut()?;
    let relay = object.remove("relay")?;
    if relay.is_null() {
        return None;
    }
    let mut ids: Vec<DaemonId> = serde_json::from_value(relay).ok()?;
    if ids.is_empty() {
        return None;
    }
    let first = ids.remove(0);
    if !ids.is_empty() {
        object.insert("relay".to_string(), serde_json::to_value(&ids).ok()?);
    }
    let mut bytes = vec![*tag];
    serde_json::to_writer(&mut bytes, &body).ok()?;
    Some((first, bytes))
}

/// The `via` the request in `payload` carries: whom its account asks
/// for — see [`Via`]. Empty where it carries none, or the bytes are not
/// a tag and a JSON object whose `via` reads, which is then the
/// handler's to refuse, as it would have been.
pub fn via(payload: &[u8]) -> Via {
    #[derive(Deserialize)]
    struct Asked {
        via: Option<Via>,
    }
    let Some((_, body)) = payload.split_first() else {
        return Via::default();
    };
    serde_json::from_slice::<Asked>(body).ok().and_then(|asked| asked.via).unwrap_or_default()
}

/// The request's bytes for the next daemon with `client`, the account
/// it was read from, added at the end of its `via`: rule 1 of [`Via`].
/// The bytes as they are where they are not a tag and a JSON object,
/// which [`peel`] has already read them as.
pub fn vouch(bytes: Vec<u8>, client: &Identity) -> Vec<u8> {
    let Some((tag, rest)) = bytes.split_first() else {
        return bytes;
    };
    let Ok(mut body) = serde_json::from_slice::<Value>(rest) else {
        return bytes;
    };
    let Some(object) = body.as_object_mut() else {
        return bytes;
    };
    let mut via: Vec<Value> = match object.remove("via") {
        Some(Value::Array(via)) => via,
        _ => Vec::new(),
    };
    let Ok(client) = serde_json::to_value(client) else {
        return bytes;
    };
    via.push(client);
    object.insert("via".to_string(), Value::Array(via));
    let mut vouched = vec![*tag];
    if serde_json::to_writer(&mut vouched, &body).is_err() {
        return bytes;
    }
    vouched
}
