// How much of something a running container is using: its memory, or
// its own disk. A client opens a channel on a run's scope — one for the
// memory, another for the disk — whose request is its tag alone, and
// the provider answers with one `response.Frame`: the count, in bytes,
// as the provider measures it, or why there is none. The measure is
// the provider's own.

export * as response from "./response/index.js";
