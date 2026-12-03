// One more file or directory the caller serves into a running
// container.
//
// A client opens a channel on a run's scope with a `request.Request` —
// where in the container, under what id, and whether a file or a
// directory — and the provider answers on that same channel with a
// `response.Frame` once the proxy has made the mount, or with why it is
// not made. The mount lives until the run ends; nothing unmounts one.
// A path that overlaps a mount the container holds is `overlaps`, an id
// it holds a FUSE mount under is `taken`, each answered without asking
// the proxy; what the proxy refuses is `error`.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
