// What a client's response frame carries on a daemon channel: one
// server frame the daemon sent on the connection, on its way to the
// program — `shared.containers.daemon.server`'s, named here since the
// path says this scope's answer lives here, and it does.

export type { Frame, Owned } from "../../../../../../../shared/containers/daemon/server/frame.js";
export { encode, decode } from "../../../../../../../shared/containers/daemon/server/frame.js";
