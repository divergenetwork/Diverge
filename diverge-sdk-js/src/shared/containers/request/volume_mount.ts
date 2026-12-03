// One volume made visible inside a container.

import { z } from "zod";
import { Mode } from "../../../provider/endpoints/volumes/mode.js";

/**
 * A volume from a listing, mounted into the container. The host side
 * is a name a listing gave and an offset of components from it, never
 * a host path, so a caller reaches a subdirectory of something it was
 * offered and nothing else. The mount STATES the mode it means the
 * volume to have, and a volume in another mode refuses the whole run.
 */
export const VolumeMount = z
  .object({
    /** Which offered volume, by the name a listing gave it. */
    volume_name: z.string(),
    /** How far into that volume to start, as path components relative to it; empty mounts the volume itself. */
    volume_relative_path: z.array(z.string()),
    /** The mode the mount means the volume to have: `persistent`, `ephemeral` or `read_only`. */
    mode: Mode,
    /**
     * The most bytes the mount's own layer may hold, for an ephemeral
     * volume: present exactly when `mode` is `ephemeral`; reserved for
     * the container's life; a write past it fails as on a full disk;
     * one layer, and one number, for each mount.
     */
    overlay_disk: z.number().int().nonnegative().optional(),
    /** Where it appears inside the container, as path components from its root. */
    container_path: z.array(z.string()),
  })
  .refine((mount) => (mount.overlay_disk !== undefined) === (mount.mode === "ephemeral"), {
    message: "`overlay_disk` is present exactly when the mode is `ephemeral`",
  });
export type VolumeMount = z.infer<typeof VolumeMount>;
