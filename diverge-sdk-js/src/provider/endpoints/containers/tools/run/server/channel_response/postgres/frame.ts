// pgwire as the container wrote it, on its way to the caller's
// database: `shared.containers.postgres`'s response frame.

export { type Frame, encode, decode } from "../../../../../../../../shared/containers/postgres/response/frame.js";
