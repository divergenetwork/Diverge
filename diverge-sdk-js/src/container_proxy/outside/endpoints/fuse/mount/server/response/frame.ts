// What a server's response frame carries for a FUSE mount: `ok` once
// the mount is complete — the mount point made, the session started,
// the path serving — and then the scope stays open for the proxy's
// life; or `error` with why not, then the finish: the path empty or
// the root, a path the proxy already mounted, a mount point it could
// not make, no FUSE on the host, a session that would not start.
// `shared.containers.fuse.ack`'s, named here since the path says this
// scope's answer lives here.

export { Frame, encode, decode } from "../../../../../../../shared/containers/fuse/ack/frame.js";
