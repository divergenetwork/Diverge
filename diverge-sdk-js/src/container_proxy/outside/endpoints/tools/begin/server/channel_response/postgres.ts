// What a server's response frame carries on a Postgres channel: pgwire
// as the container's driver wrote it, on its way to the caller's
// database — `shared.containers.postgres.response`'s, named here.

export type { Frame } from "../../../../../../../shared/containers/postgres/response/frame.js";
export { encode, decode } from "../../../../../../../shared/containers/postgres/response/frame.js";
