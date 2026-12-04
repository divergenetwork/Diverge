//! A key's thumbprint.

use base64::Engine as _;
use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use sha2::{Digest as _, Sha256};

use crate::wire::frame::auth::{PUBLIC_KEY_LEN, THUMBPRINT_LEN};

/// The RFC 7638 SHA-256 thumbprint of the ML-DSA-87 public key `key`:
/// the SHA-256 of the key as a JSON Web Key of RFC 9964 with its
/// required members alone, in lexicographic order and with nothing
/// between them —
///
/// ```text
/// {"alg":"ML-DSA-87","kty":"AKP","pub":"<pub>"}
/// ```
///
/// — `pub` the key's 2592 bytes as unpadded base64url. It is what a
/// token bound to the key carries as `cnf.jkt`, there as unpadded
/// base64url, RFC 9449 §6.1; an end computes it over the key the other
/// end sent and holds it against the one the other end's token names.
pub fn thumbprint(key: &[u8; PUBLIC_KEY_LEN]) -> [u8; THUMBPRINT_LEN] {
    let canonical = format!(r#"{{"alg":"ML-DSA-87","kty":"AKP","pub":"{}"}}"#, URL_SAFE_NO_PAD.encode(key));
    Sha256::digest(canonical.as_bytes()).into()
}
