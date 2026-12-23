// The channels a caller opens on the served scope: the provider
// serve's own, byte for byte — `0` to `8` the nine asks, `9` the
// cancel, `10` the file tree — re-exported here since the path says
// this scope's channel requests live here, and they do.

import type * as source from "../../../../../../provider/endpoints/volumes/fuse_serve/client/channel_request/frame.js";

/** The provider's FUSE serve channel requests, the same tags and the same bodies. */
export type Frame = source.Frame;
export { encode, decode, CANCELS } from "../../../../../../provider/endpoints/volumes/fuse_serve/client/channel_request/frame.js";
