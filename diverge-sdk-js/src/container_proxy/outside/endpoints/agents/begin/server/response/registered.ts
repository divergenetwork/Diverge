// What the container's program declared when it registered.

import { z } from "zod";
import { Template } from "../../../../../../../shared/containers/dependencies/template.js";
import { skipEmpty } from "../../../../../../../wire/encode.js";

/**
 * The program's answer to its registration, as `begun` carries it: the
 * dependencies it declared, each a tool container the caller deploys.
 * They are the container's for its life. The provider carries them to
 * the caller in one `registration` ask when there is at least one, and
 * reads nothing of them.
 */
export const Registered = z.object({
  /** The dependencies, in the order the program declared them. Absent when empty. */
  dependencies: skipEmpty(z.array(Template)),
});
export type Registered = z.infer<typeof Registered>;
