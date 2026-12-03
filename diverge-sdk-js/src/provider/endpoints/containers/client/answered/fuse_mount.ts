// Whether a mount is made.

import type { Answered } from "../answered.js";
import * as fuse_mount from "../../../../../shared/containers/fuse_mount/response/frame.js";

/**
 * The provider's one answer to a mount asked for while the container
 * runs, whole — made, or why not, the proxy's error included. The
 * frame is the answer: nothing refuses the ask apart from what it
 * says.
 */
export const FuseMount: Answered<fuse_mount.Frame, never> = (payload) => ({ item: fuse_mount.decode(payload) });
