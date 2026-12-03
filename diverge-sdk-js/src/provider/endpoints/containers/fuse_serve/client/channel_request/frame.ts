// What a client's channel request frame carries on a container FUSE
// serve scope.
//
// One of the nine asks, the cancel, or the tree: the
// `volumes.fuse_serve` scope's channel request, byte for byte —
// `0`–`8` the mount's asks, `9` the cancel, `10` the tree —
// answered here from a container rather than a volume. One type
// rather than two because a bridge forwards bytes: an ask a mount
// makes goes to a volume or to a container in the same frame, and
// nothing is re-encoded on the way. What the request says of cancels
// (`CANCELS`) is a volume serve's, as the frame is.

export { type Frame, encode, decode, CANCELS } from "../../../../volumes/fuse_serve/client/channel_request/frame.js";
