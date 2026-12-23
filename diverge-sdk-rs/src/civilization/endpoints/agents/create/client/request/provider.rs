//! The one provider a template pins its containers to, and the
//! volumes they mount there.

use serde::{Deserialize, Serialize};

use super::VolumeMount;
use crate::civilization::agent_log::Identity;

/// Pin every agent, or every tool, made from a template to one
/// provider, and mount that provider's volumes in each. Named on a
/// [template](crate::civilization::template::Template), and fixed with it.
///
/// A volume is a provider's own: named in that provider's listing,
/// kept on that provider's disk, and meaning nothing to any other.
/// So a container that mounts volumes can run on one provider only,
/// the one the volumes belong to, and this is where a template says
/// so — the provider by its [`Identity`], as the civilization knows it, and
/// the mounts by that provider's names. A template without one leaves
/// the provider to the create, which names it by its identity alone,
/// its volume mounts beside it: see
/// [`Inner`](crate::civilization::create::Inner).
///
/// # The identity is the civilization's
///
/// The same object the agent's log names a provider by, in an
/// [`active`](crate::civilization::agent_log::Active)
/// item: its `(issuer, subject)`. A provider the civilization does not
/// accept by that identity is the template create's error.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Provider {
    /// Which provider. See [`Identity`].
    pub identity: Identity,
    /// Volumes of that provider, made visible inside the container.
    ///
    /// Ordered, and applied in order. See [`VolumeMount`] for how one
    /// is named without a host path; the `volume_name` is a name in the
    /// civilization's listing from THAT provider. No mount's path, in any
    /// list of the template or of a create from it, is a prefix of
    /// another's: mounting INTO a directory the image owns is the
    /// point, and mounts stacking on each other is not. Empty is the
    /// template create's error: a template names a provider only for
    /// the volumes of it that it mounts. Every volume named is one the
    /// provider lists when the template is made, and the template
    /// holds it from then until the template is deleted: no volume a
    /// live template names is deleted.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub volume_mounts: Vec<VolumeMount>,
}
