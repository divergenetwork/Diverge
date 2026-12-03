// What a scope's answer came to, as far as whether it was allowed.

/**
 * The first word on whether a scope was served, told once to whoever
 * set a `Hook` on its `ScopeHandle`. The rules:
 *
 * 1. `allowed`: the server said so itself, with `ScopeHandle.allowed`,
 *    the moment whatever judges the request let it through — for a
 *    scope whose first answer is long in coming.
 * 2. `response`: the first response frame's payload, as it goes out,
 *    for the hook to read.
 * 3. `nothing`: the scope finished, or was let go, with no response
 *    before it.
 *
 * Whichever comes first is told, and nothing after it.
 */
export type Verdict = { readonly kind: "allowed" } | { readonly kind: "response"; readonly payload: Uint8Array } | { readonly kind: "nothing" };

/** What is told the `Verdict`: called once. */
export type Hook = (verdict: Verdict) => void;
