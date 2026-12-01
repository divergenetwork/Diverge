// Exposing a tool's frontend or API to the public.
//
// A tool's template, a standalone tool's own record and a dependency
// template each name what of the tool is to be reached at a public
// URL, as a list of `Expose`. The daemon keeps each one open on a
// provider that offers `expose`, and answers every request by sending
// it to the tool's door, as a frontend request or an API request of
// its own clients. What each came to is an `Exposure`, which a get
// and a list of the tool answer.

export * from "./door.js";
export * from "./expose.js";
export * from "./exposure.js";
