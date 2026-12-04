//! What both ends sign, and draw their keys under.

use hkdf::Hkdf;
use ml_dsa::{EncodedSignature, EncodedVerifyingKey, MlDsa87, Signature, VerifyingKey};
use sha2::{Digest as _, Sha384};

use super::exchange::Shared;
use crate::wire::frame::auth::{CIPHERTEXT_LEN, ENCAPSULATION_KEY_LEN, EXCHANGE_LEN, PUBLIC_KEY_LEN, SIGNATURE_LEN};
use crate::wire::seal::{KEY_LEN, Seal};

/// What a transcript begins with.
const LABEL: &[u8] = b"diverge handshake";

/// The info the connector's sending key is drawn under.
const CONNECTOR: &[u8] = b"diverge connector";

/// The info the connectee's sending key is drawn under.
const CONNECTEE: &[u8] = b"diverge connectee";

/// Which end signs.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) enum Role {
    /// The end that dialled: byte `0`.
    Connector,
    /// The end that accepted: byte `1`.
    Connectee,
}

/// The handshake's transcript — see the [rules](super#the-transcript):
/// the label, the connector's two one-time keys, the connectee's
/// one-time key and its ciphertext, and both tokens, each behind its
/// length.
pub(super) struct Transcript(Vec<u8>);

impl Transcript {
    /// The transcript of the handshake whose one-time keys, ciphertext
    /// and tokens these are.
    pub(super) fn new(
        connector_exchange: &[u8; EXCHANGE_LEN],
        encapsulation: &[u8; ENCAPSULATION_KEY_LEN],
        connectee_exchange: &[u8; EXCHANGE_LEN],
        ciphertext: &[u8; CIPHERTEXT_LEN],
        connector_token: &str,
        connectee_token: &str,
    ) -> Transcript {
        let mut bytes = Vec::with_capacity(
            LABEL.len() + 2 * EXCHANGE_LEN + ENCAPSULATION_KEY_LEN + CIPHERTEXT_LEN + 8 + connector_token.len() + connectee_token.len(),
        );
        bytes.extend_from_slice(LABEL);
        bytes.extend_from_slice(connector_exchange);
        bytes.extend_from_slice(encapsulation);
        bytes.extend_from_slice(connectee_exchange);
        bytes.extend_from_slice(ciphertext);
        for token in [connector_token, connectee_token] {
            // A token longer than a `u32` can say is one no frame
            // carried.
            bytes.extend_from_slice(&u32::try_from(token.len()).unwrap_or(u32::MAX).to_be_bytes());
            bytes.extend_from_slice(token.as_bytes());
        }
        Transcript(bytes)
    }

    /// What `role` signs: the transcript, then its byte.
    pub(super) fn signed(&self, role: Role) -> Vec<u8> {
        let mut message = self.0.clone();
        message.push(match role {
            Role::Connector => 0,
            Role::Connectee => 1,
        });
        message
    }

    /// Whether `signature` is `role`'s over this transcript, by the
    /// ML-DSA-87 public key `key`: FIPS 204 Algorithm 3, `ML-DSA.Verify`,
    /// with the empty context. The rules:
    ///
    /// 1. A signature whose encoding FIPS 204 Algorithm 27 rejects — a
    ///    malformed hint, or a response out of its bound — is no
    ///    signature.
    /// 2. Any other is checked against the key, whose every encoding of
    ///    [`PUBLIC_KEY_LEN`] bytes is a key.
    pub(super) fn proven(&self, role: Role, key: &[u8; PUBLIC_KEY_LEN], signature: &[u8; SIGNATURE_LEN]) -> bool {
        verify(key, &self.signed(role), signature)
    }

    /// The two directions the `shared` input key makes under this
    /// transcript: the connector's, then the connectee's, each a
    /// [`Seal`] that has carried nothing.
    pub(super) fn seals(&self, shared: &Shared) -> (Seal, Seal) {
        let salt = Sha384::digest(&self.0);
        let drawn = Hkdf::<Sha384>::new(Some(&salt), shared.bytes());
        let seal = |info: &[u8]| {
            let mut key = [0u8; KEY_LEN];
            drawn.expand(info, &mut key).expect("thirty-two bytes is a length HKDF-SHA-384 gives");
            Seal::new(&key)
        };
        (seal(CONNECTOR), seal(CONNECTEE))
    }
}

/// Whether `signature` is the ML-DSA-87 signature of `message` by the
/// public key `key`, pure, with the empty context: FIPS 204
/// Algorithm 3. The one check every ML-DSA-87 signature here is held
/// to — a handshake's, and a token's.
pub(crate) fn verify(key: &[u8; PUBLIC_KEY_LEN], message: &[u8], signature: &[u8; SIGNATURE_LEN]) -> bool {
    let Some(signature) = Signature::<MlDsa87>::decode(&EncodedSignature::<MlDsa87>::from(*signature)) else {
        return false;
    };
    let key = VerifyingKey::<MlDsa87>::decode(&EncodedVerifyingKey::<MlDsa87>::from(*key));
    key.verify_with_context(message, &[], &signature)
}
