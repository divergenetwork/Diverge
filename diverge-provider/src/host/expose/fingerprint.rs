//! An identity's place in the provider's URLs.

use diverge_sdk::shared::Identity;
use sha2::{Digest as _, Sha256};

/// How many characters of the digest a fingerprint keeps.
const LENGTH: usize = 32;

/// The fingerprint of `text`: the first thirty-two characters of its
/// SHA-256, written as lowercase hexadecimal. One URL path segment,
/// whatever `text` holds — an issuer is a URL of its own, with slashes
/// in it.
pub fn fingerprint(text: &str) -> String {
    let mut digest = hex::encode(Sha256::digest(text.as_bytes()));
    digest.truncate(LENGTH);
    digest
}

/// The base URL of `identity` beneath `url`:
/// `<url>/<issuer fingerprint>/<subject fingerprint>`, with no
/// trailing `/`. The same for the identity always, and another for
/// every other identity, which is what the protocol asks of it.
pub fn base(url: &str, identity: &Identity) -> String {
    format!("{url}/{}/{}", fingerprint(&identity.issuer), fingerprint(&identity.subject))
}
