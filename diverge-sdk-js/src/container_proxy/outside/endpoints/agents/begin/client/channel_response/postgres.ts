// What a client's response frame carries on a Postgres channel: pgwire
// as the database said it, on its way to the container —
// `shared.containers.postgres.response`'s, named here.

export type { Frame } from "../../../../../../../shared/containers/postgres/response/frame.js";
export { encode, decode } from "../../../../../../../shared/containers/postgres/response/frame.js";
