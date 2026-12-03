// pgwire as the database said it, on its way to the container. See `shared.containers.postgres.response.Frame`.

/**
 * pgwire as the database said it, on its way to the container. See `shared.containers.postgres.response.Frame`.
 *
 * The shared frame, under this scope's path: the path says this
 * scope's answer lives here, and it does.
 */
export type { Frame } from "../../../../../../../../shared/containers/postgres/response/frame.js";
export { encode, decode } from "../../../../../../../../shared/containers/postgres/response/frame.js";
