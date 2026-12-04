//! An issuer's key set, as it is read.

use base64::Engine as _;
use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use serde::Deserialize;

use crate::wire::frame::auth::PUBLIC_KEY_LEN;

/// An issuer's JSON Web Key Set, RFC 7517 §5: its keys, each read as
/// far as a check needs it. A key of any kind is read, so that a set
/// that also publishes keys of other kinds is a set; only an ML-DSA-87
/// key checks a token here.
#[derive(Debug, Clone, Default, Deserialize)]
pub(super) struct KeySet {
    /// The keys.
    #[serde(default)]
    keys: Vec<Jwk>,
}

/// One key of a set, as far as it is read.
#[derive(Debug, Clone, Default, Deserialize)]
pub(super) struct Jwk {
    /// `kid`: the key's id, which a token's header names.
    #[serde(default)]
    kid: Option<String>,
    /// `kty`: the key type, `AKP` for an ML-DSA-87 key, RFC 9964.
    #[serde(default)]
    kty: String,
    /// `alg`: the algorithm the key is for, `ML-DSA-87`.
    #[serde(default)]
    alg: Option<String>,
    /// `pub`: the public key, as unpadded base64url.
    #[serde(default, rename = "pub")]
    public: Option<String>,
}

impl KeySet {
    /// The key whose `kid` is `kid`, where the set holds one.
    pub(super) fn find(&self, kid: &str) -> Option<&Jwk> {
        self.keys.iter().find(|key| key.kid.as_deref() == Some(kid))
    }
}

impl Jwk {
    /// The ML-DSA-87 public key this is, RFC 9964: `kty` `AKP`, `alg`
    /// `ML-DSA-87`, and a `pub` of 2592 bytes as unpadded base64url.
    /// `None` for any other key.
    pub(super) fn ml_dsa_87(&self) -> Option<Box<[u8; PUBLIC_KEY_LEN]>> {
        if self.kty != "AKP" || self.alg.as_deref() != Some("ML-DSA-87") {
            return None;
        }
        let bytes = URL_SAFE_NO_PAD.decode(self.public.as_deref()?).ok()?;
        let key: [u8; PUBLIC_KEY_LEN] = bytes.as_slice().try_into().ok()?;
        Some(Box::new(key))
    }
}
