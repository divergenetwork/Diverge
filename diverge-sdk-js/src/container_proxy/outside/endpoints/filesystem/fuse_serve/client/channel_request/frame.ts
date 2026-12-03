// What a client's channel request frame carries on a FUSE serve scope:
// one of the nine asks, the cancel, or the tree — the
// `volumes.fuse_serve` scope's channel request, byte for byte, `0`–`8`
// the mount's asks, `9` the cancel, `10` the tree, answered here by
// the proxy from the container's filesystem. The provider's, named
// here since the path says this scope's channel request lives here;
// one type rather than two because the whole point is that a relay
// forwards bytes: the provider hands the proxy the caller's channel
// request as it arrived, and nothing is re-encoded on the way.

export { type Frame, encode, decode, CANCELS } from "../../../../../../../provider/endpoints/volumes/fuse_serve/client/channel_request/frame.js";
