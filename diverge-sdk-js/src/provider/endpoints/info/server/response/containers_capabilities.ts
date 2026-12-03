// The provider runs containers, and the platforms it runs them for.

import { z } from "zod";
import { some } from "../../../../../shared/platform.js";

/**
 * The provider runs containers, and the platforms it runs them for.
 * The object being there is the capability: a provider that runs no
 * containers sends none. The rules:
 *
 * 1. **At least one platform.** `platforms` names one or more, each
 *    once, each a platform string: `linux/amd64`, `linux/arm64`. An
 *    object whose list is empty does not decode.
 * 2. **A gate, not a choice.** A run names no platform. The provider
 *    runs the image as one of the platforms listed here that the
 *    image has, and which is the provider's to decide.
 * 3. **None of them is a run refused.** An image that has none of the
 *    platforms listed cannot be run here.
 * 4. **What it measures is its own to hold out.** `memory_usage` and
 *    `disk_usage` each say whether the provider answers that channel
 *    of a run with a count. Absent is `false`. A channel whose member
 *    is `false` is answered `Unsupported`, the first and only
 *    response of the channel, and nothing is measured.
 */
export const ContainersCapabilities = z.looseObject({
  /** The platforms the provider runs containers for: one or more, each once. */
  platforms: some,
  /** The provider answers a run's `memory_usage` channel with how much memory the container is using. Absent, `false`. */
  memory_usage: z.boolean().optional(),
  /** The provider answers a run's `disk_usage` channel with how much of its own disk the container is using. Absent, `false`. */
  disk_usage: z.boolean().optional(),
});
export type ContainersCapabilities = z.infer<typeof ContainersCapabilities>;
