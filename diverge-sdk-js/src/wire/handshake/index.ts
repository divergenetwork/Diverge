// The handshake: each end's token and its proof of the key the token
// is bound to, before the connection is anything else — and the keys
// every frame after it is sealed under.
//
// A connection's CONNECTOR is the end that dialled; its CONNECTEE, the
// end that accepted. Either may be the client half or the server half,
// so the handshake belongs to the `Connection`, before the client's
// router or the server's session is built on it. The rules:
//
// 1. The frame. Type `0`, scope and channel `0`. There are three, each
//    its own payload — see `frame.auth`: the connector's `Offer`, the
//    connectee's `Answer`, and the connector's `Proof`, in that order.
// 2. A token is bound to a key. Each end's token is an access token of
//    the one identity it presents itself as, bound to a P-256 public
//    key as RFC 9449 binds one: its `cnf` claim carries `jkt`, the
//    key's RFC 7638 thumbprint — see `thumbprint`. The two tokens need
//    not share an issuer.
// 3. The offer. The connector makes a one-time P-256 key pair and
//    sends its public half with its identity's public key and its
//    token. It is the first frame of the connection.
// 4. The answer. The connectee judges the connector's token, and holds
//    the connector's key to the thumbprint the token names. Both good,
//    it answers: a one-time key pair of its own, whose public half it
//    sends with its identity's public key, its token, and its
//    signature over the transcript by its identity key. Either bad, it
//    closes, sending nothing.
// 5. The proof. The connector judges the connectee's token, holds the
//    connectee's key to the thumbprint that token names, and checks
//    the signature against the key. All good, it sends its own
//    signature over the transcript, by its own identity key; the
//    connectee checks it against the connector's key.
// 6. Nothing else without acceptance. An end sends no frame but these,
//    and serves none, until the handshake is whole.
// 7. Judgment is each end's own. Which token an end presents, which
//    issuers it trusts, the token's signature, its expiry, and whether
//    its `(iss, sub)` is one it admits are the `Authenticator`'s, not
//    the protocol's. That the token is bound to a key, that the key
//    sent is that key, and that the other end proves it holds it, are
//    the protocol's.
// 8. Failure is a close. A first frame that is not type `0`, a
//    malformed payload, a token an end does not accept, a key that is
//    not the token's, a signature that does not check, a key exchange
//    that yields nothing, and an end with no token to present each end
//    the connection, and no frame says why — in either direction.
// 9. Exactly these. A type `0` frame after the handshake, in either
//    direction, ends the connection.
// 10. What it establishes. Each end holds the other's `Peer` — the
//     pair `(iss, sub)` — for the connection's life, and the two
//     session keys: every message after the proof is one frame sealed,
//     see `seal.Seal`.
//
// THE TRANSCRIPT, what both signatures cover and the session keys are
// drawn under:
//
//     "diverge handshake"            17 bytes, ASCII
//     the connector's one-time key   65 bytes
//     the connectee's one-time key   65 bytes
//     the connector's token's length u32, big-endian
//     the connector's token          its bytes
//     the connectee's token's length u32, big-endian
//     the connectee's token          its bytes
//
// 1. What is signed. The transcript, then one byte for who signs: `0`
//    the connector, `1` the connectee.
// 2. The signature. ECDSA over P-256 with SHA-256, as the 32 bytes of
//    `r` then the 32 bytes of `s`. Either value of `s` is accepted.
// 3. The shared secret. ECDH over P-256 of an end's one-time private
//    key and the other's one-time public key: the 32 bytes of the
//    shared point's `x`. A one-time key that is no point of the curve
//    ends the handshake.
// 4. The session keys. HKDF-SHA-256: the salt the SHA-256 of the
//    transcript, the input key the shared secret, thirty-two bytes
//    under each of `diverge connector`, the key of what the connector
//    sends, and `diverge connectee`, the key of what the connectee
//    sends.
// 5. The one-time keys are let go once the session keys are drawn.
//
// `connect` is the connector's half and `accept` the connectee's; each
// hands the connection back, sealed, as a `Handshook`. All of it is
// Web Crypto's, so either half runs wherever this package does.
//
// Its own files are flattened into it, as the Rust's are.

export * from "./accept.js";
export * from "./authenticator.js";
export * from "./connect.js";
export * from "./error.js";
export { HandshakeError as Error } from "./error.js";
export * from "./handshook.js";
export * from "./peer.js";
export * from "./thumbprint.js";
