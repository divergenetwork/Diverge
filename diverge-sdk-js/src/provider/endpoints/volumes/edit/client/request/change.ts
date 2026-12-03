// What an edit changes: the size, the mode, or both.

import { z } from "zod";
import { PostcardError, type Reader, type Writer } from "../../../../postcard.js";
import { Mode, readMode, writeMode } from "../../../mode.js";

/**
 * The three kinds of edit. A volume has two things a caller may
 * change after it exists — how many bytes it reserves, and its
 * `Mode` — and an edit changes one or the other or both at once. An
 * enum rather than two optional members, because an edit that
 * changed nothing is not an edit and the wire has no way to spell
 * one. On the wire, postcard's enum: a varint discriminant — `0` for
 * `Bytes`, `1` for `Mode`, `2` for `Both` — and the variant's members
 * after it; as JSON, serde's external tagging under the variants' own
 * names.
 *
 * `Both` is one edit, not two: a provider that cannot give the size
 * changes the mode no more than the size, and answers the refusal
 * with the volume as it was in every respect.
 */
export const Change = z.union([
  /** How many bytes the volume reserves from now on. Discriminant `0`. */
  z.strictObject({ Bytes: z.number().int().nonnegative() }),
  /** The mode the volume is in from now on. Discriminant `1`. */
  z.strictObject({ Mode }),
  /** Both at once, or neither. Discriminant `2`. */
  z.strictObject({ Both: z.object({ bytes: z.number().int().nonnegative(), mode: Mode }) }),
]);
export type Change = z.infer<typeof Change>;

/** A change as postcard writes it. */
export function writeChange(writer: Writer, change: Change): void {
  if ("Bytes" in change) {
    writer.varint(0).varint(change.Bytes);
  } else if ("Mode" in change) {
    writer.varint(1);
    writeMode(writer, change.Mode);
  } else {
    writer.varint(2).varint(change.Both.bytes);
    writeMode(writer, change.Both.mode);
  }
}

/** A change out of postcard. */
export function readChange(reader: Reader): Change {
  switch (reader.varint()) {
    case 0:
      return { Bytes: reader.varint() };
    case 1:
      return { Mode: readMode(reader) };
    case 2: {
      const bytes = reader.varint();
      return { Both: { bytes, mode: readMode(reader) } };
    }
    default:
      throw new PostcardError("varint");
  }
}
