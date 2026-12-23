//! What a record names of its own beside its template, held to what
//! the template leaves it to name.

use diverge_sdk::civilization::agent_log::Identity;
use diverge_sdk::civilization::endpoints::agents::create::client::request::{Provider, VolumeMount};

/// Why a template's provider is not one a template may name, in a
/// sentence, or `None` where it is. The rule: a template names a
/// provider only for the volumes of it that it mounts, so a provider
/// with no volume mount is refused. A template with no volume to
/// mount names no provider, and leaves the provider to each record
/// made from it.
pub fn anchored(template: Option<&Provider>) -> Option<String> {
    match template {
        Some(provider) if provider.volume_mounts.is_empty() => Some("the template names a provider and mounts no volume of it, and a template names a provider only for its volumes".to_owned()),
        _ => None,
    }
}

/// The record's own provider and volume mounts, read against its
/// template's provider: the pin a create or an edit is to check — the
/// provider in effect, with the record's own volume mounts on it — or
/// why what the record names is not its to name, in a sentence. The
/// rules:
///
/// 1. **A template's provider is the only one.** The template naming
///    a provider and the record naming one of its own is refused: the
///    record's would never be in effect.
/// 2. **A volume mount needs a provider.** The record naming a volume
///    mount, and neither the template nor the record naming a
///    provider, is refused: a volume is a provider's own.
/// 3. **Only the record's own are answered.** The pin carries the
///    record's volume mounts and none of the template's: the
///    template's were checked at its create, and are not the record's
///    to be judged for.
/// 4. **No provider, no pin.** With no provider in effect the answer
///    is `None`, and nothing of a pin is checked.
pub fn pin(template: Option<&Provider>, provider: Option<&Identity>, volume_mounts: &[VolumeMount]) -> Result<Option<Provider>, String> {
    let identity = match (template, provider) {
        (Some(_), Some(_)) => return Err("the template names a provider, and one made from it names none of its own".to_owned()),
        (Some(template), None) => Some(&template.identity),
        (None, provider) => provider,
    };
    match identity {
        Some(identity) => Ok(Some(Provider {
            identity: identity.clone(),
            volume_mounts: volume_mounts.to_vec(),
        })),
        None if volume_mounts.is_empty() => Ok(None),
        None => Err("no provider is named by the template or beside it, and a volume mount is a provider's volume".to_owned()),
    }
}
