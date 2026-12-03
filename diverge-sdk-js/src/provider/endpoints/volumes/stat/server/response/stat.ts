// What a stat says about a volume.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";
import * as volume from "../../../list/server/response/volume.js";

/**
 * What a listing says about a volume, and the two things it does not:
 * `volume` is the listing's own record of it; `bytes_used` and
 * `dirhash` are what a listing leaves out, because each costs a walk
 * of the volume and a stat pays for one volume's walk on purpose.
 *
 * Nested rather than flattened, so there is one definition of what a
 * listing says. Postcard writes a nested struct as its members in
 * place, so the wire reads the listing's record with two members
 * appended.
 */
export const Stat = z.object({
  /** The volume as a listing reports it. */
  volume: volume.Volume,
  /** How much of it is in use, in BYTES, as of the moment the provider walked the volume. */
  bytes_used: z.number().int().nonnegative(),
  /**
   * The hash of the volume's content, at the time of the stat: what
   * Go's `golang.org/x/mod/sumdb/dirhash` returns from
   * `HashDir(root, "", Hash1)` for the volume's root. A volume with no
   * file has the hash `h1:47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=`.
   * Two stats with one `dirhash` have one content between them.
   */
  dirhash: z.string(),
});
export type Stat = z.infer<typeof Stat>;

/** A stat as postcard writes it. */
export function write(writer: Writer, stat: Stat): void {
  volume.write(writer, stat.volume);
  writer.varint(stat.bytes_used).string(stat.dirhash);
}

/** A stat out of postcard. */
export function read(reader: Reader): Stat {
  const record = volume.read(reader);
  const bytes_used = reader.varint();
  const dirhash = reader.string();
  return { volume: record, bytes_used, dirhash };
}
