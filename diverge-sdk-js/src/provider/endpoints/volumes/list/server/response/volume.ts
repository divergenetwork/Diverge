// What a listing says about one volume.

import { z } from "zod";
import type { Keyed } from "../../../../../../shared/listing/keyed.js";
import type { Reader, Writer } from "../../../../postcard.js";
import { Mode, readMode, writeMode } from "../../../mode.js";

/**
 * A directory a caller may mount, under the name a provider gave it:
 * what to call it, how big it is, how old it is, what becomes of a
 * change to it, and whether the provider provides it as it is. That
 * is the whole of what a listing says about one; how much of it is
 * used and the hash of its content are a `stat` away, since each
 * costs a walk of the volume. A volume carries no path: everything a
 * caller does with one goes through its name.
 *
 * On the wire, postcard: the members in this order, `bytes` and
 * `created` varints, `mode` its discriminant, `provided` one byte.
 */
export const Volume = z.object({
  /** What to call this volume, and how to ask for it: a label, and the only handle. */
  name: z.string(),
  /** How big it is, in BYTES. */
  bytes: z.number().int().nonnegative(),
  /** When the volume came into being, in SECONDS since the Unix epoch. */
  created: z.number().int().nonnegative(),
  /** What becomes of a change to it. */
  mode: Mode,
  /** Whether the provider provides the volume as it is: one a caller may not delete or edit. */
  provided: z.boolean(),
});
export type Volume = z.infer<typeof Volume>;

/** Keyed by name: the one handle a volume has. */
export const key: Keyed<Volume> = (volume) => volume.name;

/** A volume as postcard writes it. */
export function write(writer: Writer, volume: Volume): void {
  writer.string(volume.name).varint(volume.bytes).varint(volume.created);
  writeMode(writer, volume.mode);
  writer.bool(volume.provided);
}

/** A volume out of postcard. */
export function read(reader: Reader): Volume {
  const name = reader.string();
  const bytes = reader.varint();
  const created = reader.varint();
  const mode = readMode(reader);
  const provided = reader.bool();
  return { name, bytes, created, mode, provided };
}
