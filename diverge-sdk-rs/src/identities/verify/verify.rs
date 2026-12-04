//! Verifying a token.

use base64::Engine as _;
use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use serde::Deserialize;

use super::{KeySets, Verified, VerifyError};
use crate::identities::claims::{Confirmation, claims, now};
use crate::wire::frame::auth::SIGNATURE_LEN;
use crate::wire::handshake::verify;

/// The one algorithm a key set checks — see the [rules](super), rule
/// 2.
const ALG: &str = "ML-DSA-87";

/// The leeway, in seconds, `exp` is checked with.
const LEEWAY: i64 = 60;

/// A token's header, as far as it is read.
#[derive(Debug, Deserialize)]
struct Header {
    alg: String,
    kid: Option<String>,
}

/// `aud`: one audience, or several.
#[derive(Debug, Deserialize)]
#[serde(untagged)]
enum Audience {
    One(String),
    Many(Vec<String>),
}

impl Audience {
    /// Whether `audience` is among these.
    fn holds(&self, audience: &str) -> bool {
        match self {
            Audience::One(one) => one == audience,
            Audience::Many(many) => many.iter().any(|one| one == audience),
        }
    }
}

/// The claims a verified token is answered by, and checked by.
#[derive(Debug, Deserialize)]
struct Checked {
    iss: String,
    sub: String,
    exp: i64,
    aud: Option<Audience>,
    cnf: Option<Confirmation>,
}

impl KeySets {
    /// `token`, an access token bound to a key, judged — see the
    /// [rules](super): its issuer accepted by `trusted`, its signature
    /// that issuer's, it unexpired, its `aud` holding `audience` where
    /// one is given, and its `cnf` naming a key's thumbprint, else
    /// [`VerifyError::Unbound`]. The answer is who it names, and that
    /// thumbprint.
    pub async fn verify(
        &self,
        token: &str,
        trusted: impl Fn(&str) -> bool,
        audience: Option<&str>,
    ) -> Result<Verified, VerifyError> {
        let issuer = claims(token).and_then(|claims| claims.iss).ok_or(VerifyError::Malformed)?;
        if !trusted(&issuer) {
            return Err(VerifyError::Untrusted(issuer));
        }
        // Rule 2: three parts, the header JSON.
        let mut parts = token.split('.');
        let (Some(header), Some(payload), Some(signature), None) = (parts.next(), parts.next(), parts.next(), parts.next()) else {
            return Err(VerifyError::Malformed);
        };
        let read: Header = URL_SAFE_NO_PAD
            .decode(header)
            .ok()
            .and_then(|bytes| serde_json::from_slice(&bytes).ok())
            .ok_or(VerifyError::Malformed)?;
        if read.alg != ALG {
            return Err(VerifyError::Algorithm(read.alg));
        }
        let kid = read.kid.ok_or(VerifyError::Malformed)?;
        // Rules 3 to 6.
        let keys = self.keys(&issuer, &kid).await?;
        let jwk = keys.find(&kid).ok_or_else(|| VerifyError::UnknownKey { issuer: issuer.clone(), kid: kid.clone() })?;
        // Rule 7.
        let key = jwk.ml_dsa_87().ok_or_else(|| VerifyError::Invalid(format!("the key `{kid}` is not an ML-DSA-87 key")))?;
        let signature: [u8; SIGNATURE_LEN] = URL_SAFE_NO_PAD
            .decode(signature)
            .ok()
            .and_then(|bytes| bytes.as_slice().try_into().ok())
            .ok_or_else(|| VerifyError::Invalid("the signature is not an ML-DSA-87 signature as base64url".to_string()))?;
        let signed = &token[..header.len() + 1 + payload.len()];
        if !verify(&key, signed.as_bytes(), &signature) {
            return Err(VerifyError::Invalid("the signature is not the key's".to_string()));
        }
        let bytes = URL_SAFE_NO_PAD.decode(payload).map_err(|_| VerifyError::Invalid("the payload is not base64url".to_string()))?;
        let checked: Checked =
            serde_json::from_slice(&bytes).map_err(|error| VerifyError::Invalid(format!("the claims are not those required: {error}")))?;
        if checked.iss != issuer {
            return Err(VerifyError::Invalid(format!("the issuer `{}` is not `{issuer}`", checked.iss)));
        }
        if checked.exp < now().saturating_sub(LEEWAY) {
            return Err(VerifyError::Invalid("the token has expired".to_string()));
        }
        if let Some(audience) = audience {
            match &checked.aud {
                Some(aud) if aud.holds(audience) => {}
                Some(_) => return Err(VerifyError::Invalid(format!("the audience does not hold `{audience}`"))),
                None => return Err(VerifyError::Invalid("the token has no audience".to_string())),
            }
        }
        // Rule 8.
        let thumbprint = checked.cnf.as_ref().and_then(Confirmation::thumbprint).ok_or(VerifyError::Unbound)?;
        Ok(Verified { issuer: checked.iss, subject: checked.sub, expires: checked.exp, thumbprint })
    }
}
