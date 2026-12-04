// What the container's program declared when it registered.

import { z } from "zod";
import { Grant } from "../../../../../../../shared/permission/grant.js";
import { skipEmpty } from "../../../../../../../wire/encode.js";

/**
 * The program's answer to its registration, as `begun` carries it:
 * the permissions it holds over the daemon, the container's for its
 * life. A tool container declares no dependencies — a list its
 * program answers with is ignored by the proxy, and none rides here.
 * The provider carries them to the caller in one `registration` ask
 * when there is at least one, and reads nothing of them.
 */
export const Registered = z.object({
  /** What the program may ask of the daemon, as grants, in the order it declared them. Absent when empty. */
  permissions: skipEmpty(z.array(Grant)),
});
export type Registered = z.infer<typeof Registered>;
