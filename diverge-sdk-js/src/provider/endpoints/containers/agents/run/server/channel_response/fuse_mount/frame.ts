// What a server's response frame carries for a FUSE mount made while
// the container runs.

/**
 * `mounted` once the mount is serving; `overlaps`, `taken` or
 * `unsupported` for a request the provider refuses on its own
 * account, without asking the proxy; `error` for one the proxy
 * refused, in its words — exactly one, then the finish, and a
 * `mounted` before any ask of the id. See
 * `shared.containers.fuse_mount.response.Frame`, the shared frame,
 * under this channel's path.
 */
export { Frame, encode, decode } from "../../../../../../../../shared/containers/fuse_mount/response/frame.js";
