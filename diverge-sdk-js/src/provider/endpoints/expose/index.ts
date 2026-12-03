// Serving a frontend or an API to the public, through the provider.
//
// A provider that exposes accepts HTTP requests at URLs of its own
// and forwards each to the connected identity that exposed the URL,
// on that identity's own connection. Two requests:
//
// | request | does |
// |---------|------|
// | `url` | answers the base URL of the caller's identity |
// | `run` | exposes one path beneath that base, for as long as its scope is open |
//
// The rules:
//
// 1. **The capability.** A provider that does not state `expose`
//    answers each of the two requests with exactly one response,
//    `unsupported`, and the finish follows it.
// 2. **One base per identity.** Every `url` of one identity is
//    answered with the same base URL; the bases of two identities
//    differ.
// 3. **The URL of an exposure.** The base URL of the identity that
//    opened it, `/`, and the exposure's `path`. A request to that URL,
//    or beneath it, is a request to the exposure.
// 4. **A path is the identity's.** Two exposures of one identity
//    never have the same path; two of two identities may.
// 5. **The scope is the exposure.** An exposure exists from its
//    `exposed` to the finish of its `run` scope. At the scope's end
//    every request to it in flight is dropped.
// 6. **The header removed.** The provider removes every header named
//    `diverge.network`, in any letter case, from every request it
//    forwards.

export * as path from "./path.js";
export * as run from "./run/index.js";
export * as url from "./url/index.js";
