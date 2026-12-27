//! What `POST /register` answers with: the dependencies the program wants
//! beside it, each one a tool container the caller deploys.

use serde::{Deserialize, Serialize};

use crate::shared::containers::dependencies::Template;

/// The body of a `2xx` to `POST /register`.
///
/// Fixed for the container's life, as the arguments are: registration
/// happens once, and this is what the program says it needs, once. An
/// empty answer — `{}` is one — is a program that needs nothing. The
/// proxy carries them to the provider on its `Begun`, and the provider
/// asks the caller to deploy each dependency; see [`Template`] for what a
/// dependency is, and for what the image can say of one and what it
/// cannot.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, Default)]
pub struct Response {
    /// The dependencies, in the order the program names them. A tool
    /// container's are ignored.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub dependencies: Vec<Template>,
}
