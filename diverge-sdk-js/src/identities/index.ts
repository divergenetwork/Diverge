// The host's OpenID Connect identities: one file each, signed in, kept
// fresh — the Rust SDK's `identities`, on the same files.
//
// An identity is one subject at one issuer, signed in once and then
// kept signed in by its refresh token. Every Diverge program on a host
// shares the identities under its root, Rust and Node alike:
//
//   <root>/identities/
//     https%3A%2F%2Fauth.example.com/   the issuer, percent-encoded
//       alice.json                      the identity, by subject
//       alice.key                       its key on this host
//       alice.lock                      its lock
//
// The rules, the Rust's:
//
// 1. **Names.** The issuer's folder and the subject's file are each
//    the name percent-encoded: every byte but `A–Z a–z 0–9 - . _ ~` as
//    `%XX`, and the first character too where the name would otherwise
//    be one Windows reserves, or a trailing `.`, which Windows drops.
// 2. **Owner-only.** The folders are made `0700` and the files `0600`
//    on Unix; on Windows they take the user profile's ACL.
// 3. **Turns.** Every reader and writer of an identity takes its
//    `.lock` first, with `file_lock.waitExclusive` — the operating
//    system's own lock, the one the Rust programs take — and lets it go
//    last. A file is written whole to a staging file beside it and
//    renamed over it, so a file is never half written.
// 4. **A token, fresh.** `accessToken` and `idToken` take the lock,
//    read the file, and answer the token if it is good for longer than
//    the `validFor` asked; else they refresh, write the file, let the
//    lock go, and answer the new token. A handshake presents the access
//    token, bound to the identity's key on this host as RFC 9449 —
//    DPoP — binds one. The key is ML-DSA-87, FIPS 204, and so is every
//    proof it signs, RFC 9964; the token must be a JWT signed ML-DSA-87.
// 5. **Signed out.** A refresh the issuer refuses as `invalid_grant` is
//    `signed_out`; the file is kept. An identity whose key on this host
//    is missing, or of a former kind — a P-256 key from before keys
//    were ML-DSA-87 — holds a refresh token no new key spends: its
//    refusal is `rekeyed`, and the identity signs in again.
// 6. **Login.** OAuth's device authorization grant, RFC 8628, as a
//    public client, under the identity's lock from beginning to end.
// 7. **The subject** is the ID token's `sub`, read without the
//    signature checked, as OpenID Connect Core §3.1.3.7 allows for one
//    taken from the token endpoint itself.
// 8. **The audience** is what the login asked for as `resource`, asked
//    again at every refresh.
// 9. **Verifying another end's access token** is `KeySets.verify`.
// 10. **A program's own side** is `Own`; **a client's side**,
//     `Presenter`, which is a `wire.client.Authenticator`.
//
// `Token` is a token handed out: it has no way out but `expose`. The
// file's own record has no public type at all. No token and no key is
// ever printed or logged here.
//
// Node only: exported from `@diverge/sdk/node`.

export * from "./error.js";
export * from "./identities.js";
export * from "./key.js";
export * from "./login/index.js";
export { Name, nameText } from "./name.js";
export * from "./own.js";
export * from "./path_name.js";
export * from "./presenter.js";
export * from "./token.js";
export * from "./verify/index.js";
export * as verify from "./verify/index.js";
