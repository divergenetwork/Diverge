//! The one-time key exchange: X25519 and ML-KEM-1024, together.

use ml_kem::array::Array;
use ml_kem::{Decapsulate as _, DecapsulationKey, EncapsulationKey, KeyExport as _, MlKem1024};
use rand::Rng as _;
use x25519_dalek::{PublicKey, StaticSecret};
use zeroize::Zeroizing;

use crate::wire::frame::auth::{CIPHERTEXT_LEN, ENCAPSULATION_KEY_LEN, EXCHANGE_LEN};

/// The length of the input key the session keys are drawn from, in
/// bytes: the ML-KEM-1024 shared secret, then the X25519 one.
pub(super) const SHARED_LEN: usize = 64;

/// What the exchange agrees on: the ML-KEM-1024 shared secret's 32
/// bytes, then the X25519 shared secret's 32. Zeroed when it is
/// dropped.
pub(super) struct Shared(Zeroizing<[u8; SHARED_LEN]>);

impl Shared {
    /// The input key, `kem ‖ x25519`, or `None` where the X25519
    /// shared secret is all zero: the other end's one-time key is a
    /// point of small order, and the exchange yields nothing.
    fn new(kem: &[u8], x25519: &x25519_dalek::SharedSecret) -> Option<Shared> {
        if !x25519.was_contributory() {
            return None;
        }
        let mut shared = Zeroizing::new([0u8; SHARED_LEN]);
        shared[..32].copy_from_slice(kem);
        shared[32..].copy_from_slice(x25519.as_bytes());
        Some(Shared(shared))
    }

    /// The input key's bytes.
    pub(super) fn bytes(&self) -> &[u8; SHARED_LEN] {
        &self.0
    }
}

/// The connector's one-time keys: an X25519 secret and an ML-KEM-1024
/// decapsulation key, made for one handshake, their public halves sent
/// in its [`Offer`](crate::wire::frame::auth::Offer), and their private
/// halves spent on the one agreement and let go.
pub(super) struct Offered {
    x25519: StaticSecret,
    kem: DecapsulationKey<MlKem1024>,
}

impl Offered {
    /// New keys, from the system's randomness: 32 bytes for the X25519
    /// secret, and the 64 bytes `d ‖ z` of FIPS 203 Algorithm 19 for
    /// the ML-KEM-1024 key pair.
    pub(super) fn new() -> Offered {
        let mut x25519 = Zeroizing::new([0u8; 32]);
        rand::rng().fill_bytes(x25519.as_mut());
        let mut kem = Zeroizing::new([0u8; 64]);
        rand::rng().fill_bytes(kem.as_mut());
        Offered::from_seeds(*x25519, *kem)
    }

    /// The keys these seeds make: the X25519 secret, and the
    /// ML-KEM-1024 seed `d ‖ z`.
    fn from_seeds(x25519: [u8; 32], kem: [u8; 64]) -> Offered {
        Offered { x25519: StaticSecret::from(x25519), kem: DecapsulationKey::from_seed(Array::from(kem)) }
    }

    /// The public X25519 key, as it is sent.
    pub(super) fn exchange(&self) -> [u8; EXCHANGE_LEN] {
        PublicKey::from(&self.x25519).to_bytes()
    }

    /// The encapsulation key, as it is sent.
    pub(super) fn encapsulation(&self) -> [u8; ENCAPSULATION_KEY_LEN] {
        self.kem.encapsulation_key().to_bytes().into()
    }

    /// What these keys and the connectee's answer agree on: its X25519
    /// key `theirs` and the `ciphertext` it encapsulated to this end's
    /// encapsulation key. `None` where the X25519 shared secret is all
    /// zero. A ciphertext that is not the encapsulation of anything
    /// decapsulates, as FIPS 203 has it, to a secret the connectee does
    /// not hold, and the first sealed frame does not open.
    pub(super) fn agree(self, theirs: &[u8; EXCHANGE_LEN], ciphertext: &[u8; CIPHERTEXT_LEN]) -> Option<Shared> {
        let x25519 = self.x25519.diffie_hellman(&PublicKey::from(*theirs));
        let kem = Zeroizing::new(self.kem.decapsulate(&Array::from(*ciphertext)));
        Shared::new(kem.as_slice(), &x25519)
    }
}

/// What the connectee answers an offer with: its own one-time X25519
/// public key and the ML-KEM-1024 ciphertext, both sent in its
/// [`Answer`](crate::wire::frame::auth::Answer), and what the two
/// agree on.
pub(super) struct Answered {
    /// The connectee's one-time X25519 public key.
    pub(super) exchange: [u8; EXCHANGE_LEN],
    /// The ciphertext, encapsulated to the connector's encapsulation
    /// key.
    pub(super) ciphertext: [u8; CIPHERTEXT_LEN],
    /// What the exchange agrees on.
    pub(super) shared: Shared,
}

impl Answered {
    /// The answer to the connector's X25519 key `theirs` and its
    /// `encapsulation` key, from the system's randomness: a one-time
    /// X25519 secret, spent at once, and the 32 bytes `m` of FIPS 203
    /// Algorithm 17. `None` where the encapsulation key is not one —
    /// its coefficients not reduced, FIPS 203 §7.2 — or the X25519
    /// shared secret is all zero.
    pub(super) fn new(theirs: &[u8; EXCHANGE_LEN], encapsulation: &[u8; ENCAPSULATION_KEY_LEN]) -> Option<Answered> {
        let mut x25519 = Zeroizing::new([0u8; 32]);
        rand::rng().fill_bytes(x25519.as_mut());
        let mut m = Zeroizing::new([0u8; 32]);
        rand::rng().fill_bytes(m.as_mut());
        Answered::from_seeds(theirs, encapsulation, *x25519, *m)
    }

    /// The answer these seeds make: the X25519 secret, and the
    /// encapsulation's randomness `m`.
    fn from_seeds(theirs: &[u8; EXCHANGE_LEN], encapsulation: &[u8; ENCAPSULATION_KEY_LEN], x25519: [u8; 32], m: [u8; 32]) -> Option<Answered> {
        let key = EncapsulationKey::<MlKem1024>::new(&Array::from(*encapsulation)).ok()?;
        let secret = StaticSecret::from(x25519);
        let exchange = PublicKey::from(&secret).to_bytes();
        let shared_x25519 = secret.diffie_hellman(&PublicKey::from(*theirs));
        drop(secret);
        let (ciphertext, kem) = key.encapsulate_deterministic(&Array::from(m));
        let kem = Zeroizing::new(kem);
        let shared = Shared::new(kem.as_slice(), &shared_x25519)?;
        Some(Answered { exchange, ciphertext: ciphertext.into(), shared })
    }
}
