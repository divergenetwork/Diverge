// A run refused because of a volume it names.

import { z } from "zod";

/** The volume a run request named whose mode the provider does not mount into containers at all: its `mount` for the mode is `false`. The first and only response of its scope, then the finish, with nothing fetched and nothing deployed. */
export const VolumeMountUnsupported = z.strictObject({
  /** The `volume_name` of the volume, as the request named it. */
  name: z.string(),
});
export type VolumeMountUnsupported = z.infer<typeof VolumeMountUnsupported>;
