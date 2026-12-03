// A run refused because of a volume it names.

import { z } from "zod";

/** The volume a run request named that is held exclusively at the time — under a stat, a read, a write, a filetree, an edit or a delete of the same caller — and so refused the run; a caller waits for the operation to end and asks again. The first and only response of its scope, then the finish, with nothing fetched and nothing deployed. */
export const VolumeHeld = z.strictObject({
  /** The `volume_name` of the volume, as the request named it. */
  name: z.string(),
});
export type VolumeHeld = z.infer<typeof VolumeHeld>;
