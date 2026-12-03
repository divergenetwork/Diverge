// The host's accounts at `identity.diverge.network`: one file each,
// signed in at the issuer of its own tokens, and what each may ask of
// `identity.diverge.network` as itself — the Rust SDK's
// `identity_diverge_network`, on the same files.
//
// Every subject at `identity.diverge.network` is `<username>.<name>`.
// An **account** is its owner — one user of who issued its own
// sign-in, `github` or `google`, written `<issuer>.<id>` — and what
// proves it is its issuer's own token, which this module signs in for
// and keeps:
//
//   <root>/identity.diverge.network/
//     github.12345.json        the account, by issuer and id
//     github.12345.lock        its lock
//
// The rules, the Rust's:
//
// 1. **The issuers are a table** — `ISSUERS`.
// 2. **Signed in by a device code**, RFC 8628, at the issuer, as the
//    client `identity.diverge.network` is there.
// 3. **Whose it is, learned after** — see `who` — so an account's file
//    is written once the login ends, and is named by what it found.
// 4. **Replacing.** A login as a user already signed in replaces that
//    account's file.
// 5. **Owner-only**, and written whole to a staging file and renamed.
// 6. **Turns.** Every reader and writer of an account's tokens takes
//    its `.lock` first, with `file_lock.waitExclusive` — the operating
//    system's own lock, the one the Rust programs take — and lets it go
//    as soon as it has a token good to use, before the request the
//    token is for. `list` reads names and no file, and takes no lock.
// 7. **A token, good now** — `Accounts.token`, the one way a token is
//    had from a file; an expired one is renewed under the lock.
// 8. **No token is answered** by the `Accounts`' requests.
// 9. **A store of one's own.** A program that keeps accounts elsewhere
//    holds each account's `Tokens` itself, keeps them good with `good`
//    and `renew` under its own lock, signs one in with `begin` and
//    `Device.wait`, and asks with the free functions of `service`.
//
// No token is ever printed or logged here.
//
// Node only: exported from `@diverge/sdk/node`.

export * from "./account.js";
export * from "./accounts.js";
export * from "./error.js";
export * from "./info.js";
export * from "./issuer.js";
export * from "./login.js";
export * from "./pending.js";
export * from "./service.js";
export * from "./subject.js";
export * from "./tokens.js";
