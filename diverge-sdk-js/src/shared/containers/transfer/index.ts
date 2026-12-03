// One file, from this container into another, without the caller in
// between.
//
// A client opens a channel on the scope of the container the file is
// in with a `request.Request`, and the provider answers with a
// `response.Frame` once the file is at the destination, or with the
// exchange's error. The bytes never reach the client. The client must
// be running BOTH containers; one it is not running and an id under
// which nothing runs are refused with the same error.

export * as request from "./request/index.js";
export * as response from "./response/index.js";
