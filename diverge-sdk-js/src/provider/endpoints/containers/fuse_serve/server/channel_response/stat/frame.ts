// What a server's channel response frame carries on a stat channel of a
// container FUSE serve: What the entry is and how long, that there is nothing there, or an error. See `shared.containers.fuse.stat.response`.

export { Frame, encode, decode } from "../../../../../../../shared/containers/fuse/stat/response/frame.js";
