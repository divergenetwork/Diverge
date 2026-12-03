// The container's id.

import { z } from "zod";
import { Source } from "./source.js";

/**
 * What the provider decided to call this container, and where its
 * image came from. An object rather than a bare string, so a provider
 * has somewhere to say more of the container's identity.
 */
export const Id = z.object({
  /**
   * The id itself: opaque, the provider's to mint, and a capability —
   * holding it is what lets its runner name the container, so it is
   * unguessable.
   */
  id: z.string(),
  /** Where the provider took the container's image from. */
  source: Source,
});
export type Id = z.infer<typeof Id>;
