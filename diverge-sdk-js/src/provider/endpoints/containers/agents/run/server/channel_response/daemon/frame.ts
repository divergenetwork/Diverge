// One client frame the program sent on the connection.

/**
 * One client frame the program sent on the connection, on its way to
 * the daemon. See `shared.containers.daemon.client.Frame`, the shared
 * frame, under this channel's path.
 */
export { type Frame, encode, decode } from "../../../../../../../../shared/containers/daemon/client/frame.js";
