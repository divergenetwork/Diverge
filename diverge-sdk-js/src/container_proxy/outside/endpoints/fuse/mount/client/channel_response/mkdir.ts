// What a client's response frame carries on a `mkdir` channel: the
// change made, or why not, relayed — `shared.containers.fuse.mkdir.response`'s,
// an `ack`, named here since the path says this scope's answer lives
// here.

export { Frame, encode, decode } from "../../../../../../../shared/containers/fuse/mkdir/response/index.js";
