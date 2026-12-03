// The directory a build reads from.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";
import { readStrings, writeStrings } from "../../../codec.js";

/**
 * A directory of one of the caller's volumes, as the context and the
 * working directory of a build: the same two members a `VolumeMount`
 * names its host side by, and nothing else.
 *
 * The build reads it — the Containerfile's `COPY` and `ADD` resolve
 * against it — and writes nothing into it, so there is no mode: a
 * build takes the volume's shared hold for its life, as a mount does.
 * The path is components into the volume, so a caller cannot escape
 * upward: `..` is a name, not an instruction.
 */
export const Context = z.object({
  /** Which volume, by the name a listing gave it. */
  volume_name: z.string(),
  /** How far into that volume the context is, as path components relative to it. Empty is the volume itself. */
  volume_relative_path: z.array(z.string()),
});
export type Context = z.infer<typeof Context>;

/** As postcard. */
export function writeContext(writer: Writer, context: Context): void {
  writer.string(context.volume_name);
  writeStrings(writer, context.volume_relative_path);
}

/** Read from postcard. */
export function readContext(reader: Reader): Context {
  return { volume_name: reader.string(), volume_relative_path: readStrings(reader) };
}
