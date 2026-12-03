// A run refused because of a volume it names.

import { z } from "zod";

/** The volume a run request named that a running container has mounted at the time, on a provider whose `mount_many` for the volume's mode is `false`. The first and only response of its scope, then the finish, with nothing fetched and nothing deployed. */
export const VolumeMounted = z.strictObject({
  /** The `volume_name` of the volume, as the request named it. */
  name: z.string(),
});
export type VolumeMounted = z.infer<typeof VolumeMounted>;
