// Pinning a template's containers to one provider, with its volumes.

import { z } from "zod";
import { Identity } from "../../../../../agent_log/identity.js";
import { VolumeMount } from "./volume_mount.js";
import { skipEmpty } from "../../../../../../wire/encode.js";

/**
 * Pin every agent, or every tool, made from a template to one
 * provider, and mount that provider's volumes in each. Named on a
 * template, and fixed with it; a create names a provider by its
 * identity alone, its volume mounts beside it. A volume is a
 * provider's own, so a container that mounts volumes can run on one
 * provider only.
 */
export const Provider = z.object({
  /** Which provider. */
  identity: Identity,
  /** Volumes of that provider, made visible inside the container, in order. Absent, none: the pin alone. */
  volume_mounts: skipEmpty(z.array(VolumeMount)),
});
export type Provider = z.infer<typeof Provider>;
