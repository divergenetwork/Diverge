// What a server's channel response frame carries on a read channel of a
// container FUSE serve: The file's bytes, that there are none, or an error. See `shared.containers.fuse.read.response`.

export { Frame, encode, decode } from "../../../../../../../shared/containers/fuse/read/response/frame.js";
