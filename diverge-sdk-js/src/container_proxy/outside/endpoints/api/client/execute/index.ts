// Performing an API request.
//
// Only the opening is this endpoint's own: the handle that writes the
// body and the stream that reads the answer are the `frontend`
// request's, since the two carry the same input and the same output.

export * from "./execute.js";
export { ExecuteError, ExecuteHandle, ExecuteStream, ExecuteStreamError } from "../../../frontend/client/execute/index.js";
export type { ExecuteErrorKind, ExecuteStreamErrorKind } from "../../../frontend/client/execute/index.js";
