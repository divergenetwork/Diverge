// A run refused because of a volume it names.

import { z } from "zod";

/** The volume a run request named that a FUSE serve holds at the time, on a provider whose `mount_and_fuse_serve` for the volume's mode is `false`. The first and only response of its scope, then the finish, with nothing fetched and nothing deployed. */
export const VolumeFuseServed = z.strictObject({
  /** The `volume_name` of the volume, as the request named it. */
  name: z.string(),
});
export type VolumeFuseServed = z.infer<typeof VolumeFuseServed>;
