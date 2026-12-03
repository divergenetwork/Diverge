// One file, or one directory, the caller serves live into the container.

import { z } from "zod";

/**
 * A file or a directory the caller keeps, mounted into the container
 * over FUSE: where, and under what id. Which of the two it is, is which
 * list of the `Container` it is on. The provider mounts every one
 * before it answers the run's id; every read, write, listing, removal,
 * rename and new directory is then one exchange of `fuse`, carrying the
 * id. A file mount can be overwritten in place but never deleted,
 * moved or replaced by a rename; a directory mount's every entry can,
 * and its root alone is fixed. Nothing here says a mount may not
 * change: a caller that wants one unchangeable refuses the asks.
 */
export const FuseMount = z.object({
  /**
   * Where the mount appears inside the container, as path components
   * from its root. No component is empty, `.` or `..`; the path is not
   * the root, is no other mount's, and lies inside none and holds none.
   */
  container_path: z.array(z.string()),
  /** The caller's own id for the mount, echoed back on every ask. Two mounts on one request, on either list, may not share one. */
  id: z.string(),
});
export type FuseMount = z.infer<typeof FuseMount>;
