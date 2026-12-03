// What a server's response frame carries on a daemon channel: one
// client frame the program sent on the connection, on its way to the
// daemon — `shared.containers.daemon.client`'s, named here.

export type { Frame, Owned } from "../../../../../../../shared/containers/daemon/client/frame.js";
export { encode, decode } from "../../../../../../../shared/containers/daemon/client/frame.js";
