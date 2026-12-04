// What a server's response frame carries for a volume listing.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import type { Change } from "../../../../../../shared/listing/change.js";
import { Reader, Writer } from "../../../../postcard.js";
import { Volume, read, write } from "./volume.js";

/**
 * One frame of a volume listing. The volumes the caller has, each
 * `added`; then `listed`; then, for as long as the scope is open, a
 * frame per change — `added`, `changed` (its `bytes` or `mode`
 * changed), `removed` — until the caller's cancel. `unsupported`, an
 * `error` and `already_open` end the scope.
 *
 * On the wire one tag byte, then the variant's own bytes: a volume as
 * postcard, the error as JSON, nothing for the rest.
 */
export const Frame = z.union([
  /** A volume the caller has, listed. Tag `0`. */
  z.strictObject({ added: Volume }),
  /** A volume listed already, whose `bytes` or `mode` changed. Tag `1`. */
  z.strictObject({ changed: Volume }),
  /** A volume listed already, gone. Tag `2`. */
  z.strictObject({ removed: Volume }),
  /** Every volume the caller had when the scope opened has been sent. Tag `3`. */
  z.literal("listed"),
  /** The provider keeps no volumes: no mode is among its capabilities. Tag `4`. */
  z.literal("unsupported"),
  /** A failure. Tag `5`. */
  z.strictObject({ error: Error }),
  /** Refused: this connection has a volume listing open already. Tag `6`. */
  z.literal("already_open"),
]);
export type Frame = z.infer<typeof Frame>;

const ADDED = 0;
const CHANGED = 1;
const REMOVED = 2;
const LISTED = 3;
const UNSUPPORTED = 4;
const ERROR = 5;
const ALREADY_OPEN = 6;

/** A volume after its tag, as postcard. */
function volume(tag: number, value: Volume): Uint8Array {
  const writer = new Writer().u8(tag);
  write(writer, value);
  return writer.finish();
}

/** The tag, then the variant's own bytes. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "listed":
      return Uint8Array.of(LISTED);
    case "unsupported":
      return Uint8Array.of(UNSUPPORTED);
    case "already_open":
      return Uint8Array.of(ALREADY_OPEN);
  }
  if ("added" in frame) {
    return volume(ADDED, frame.added);
  }
  if ("changed" in frame) {
    return volume(CHANGED, frame.changed);
  }
  if ("removed" in frame) {
    return volume(REMOVED, frame.removed);
  }
  return tagged(ERROR, json(Error, frame.error));
}

/** A frame out of its payload: the tag, then the variant's own bytes. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ADDED:
      return { added: read(new Reader(rest)) };
    case CHANGED:
      return { changed: read(new Reader(rest)) };
    case REMOVED:
      return { removed: read(new Reader(rest)) };
    case LISTED:
      return "listed";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case ALREADY_OPEN:
      return "already_open";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}

/** What the frame tells a listing; `null` for the answers that end the scope. */
export function change(frame: Frame): Change<Volume> | null {
  if (frame === "listed") {
    return { kind: "listed" };
  }
  if (typeof frame === "string" || "error" in frame) {
    return null;
  }
  if ("added" in frame) {
    return { kind: "added", item: frame.added };
  }
  if ("changed" in frame) {
    return { kind: "changed", item: frame.changed };
  }
  return { kind: "removed", item: frame.removed };
}
