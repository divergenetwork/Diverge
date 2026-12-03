// One HTTP request to the program's frontend, beneath `/frontend`.
//
// The server opens it with the request's head and gets the program's
// response — its head, then its body — until it ends or the server
// cancels it; it sends the request's body on channels. The request,
// its answer and its rules are `shared.containers.frontend`'s.

export * as client from "./client/index.js";
export * as server from "./server/index.js";
