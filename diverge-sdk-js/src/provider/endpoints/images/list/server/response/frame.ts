// What a server's response frame carries for an image listing.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Error } from "../../../../../../shared/error.js";
import type { Change } from "../../../../../../shared/listing/change.js";
import { encode as postcard } from "../../../../postcard.js";
import { body, errorPayload, readError } from "../../../codec.js";
import { Image, readImage, writeImage } from "./image.js";

/**
 * An image added, changed or removed; the word that the listing is
 * whole; the news that the provider has no Store; a failure; or that
 * a listing is open already. First every image the caller owns, each
 * `added`; then exactly one `listed`; then, for the scope's life,
 * every change. The finish follows the caller's cancel, the caller
 * gone, or exactly one `unsupported`, `error` or `already_open`.
 *
 * A payload leads with one byte saying which — `0` `added`, `1`
 * `changed`, `2` `removed`, `3` `listed`, `4` `unsupported`, `5`
 * `error`, `6` `already_open` — and the rest is the image's postcard,
 * the error's JSON, or nothing.
 */
export const Frame = z.union([
  /** An image the caller owns, listed now and not before. Tag `0`. */
  z.strictObject({ added: Image }),
  /** An image listed already, as it is now. Tag `1`. */
  z.strictObject({ changed: Image }),
  /** An image listed already, owned no more: as it was last sent. Tag `2`. */
  z.strictObject({ removed: Image }),
  /** Every image the caller owned when the scope opened has been sent. Tag `3`. */
  z.literal("listed"),
  /** The provider has no Store, and nothing was listed. Tag `4`. */
  z.literal("unsupported"),
  /** A failure. See `shared.error.Error` for why it says so little. Tag `5`. */
  z.strictObject({ error: Error }),
  /** This connection has an image listing open already; nothing was listed. Tag `6`. */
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

/** The tag, then the image's postcard, the error's JSON, or nothing. */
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
    return tagged(ADDED, postcard(frame.added, writeImage));
  }
  if ("changed" in frame) {
    return tagged(CHANGED, postcard(frame.changed, writeImage));
  }
  if ("removed" in frame) {
    return tagged(REMOVED, postcard(frame.removed, writeImage));
  }
  return errorPayload(ERROR, frame.error);
}

/** A frame out of its payload; a tag that names no variant is `unexpected_tag`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ADDED:
      return { added: body(rest, readImage) };
    case CHANGED:
      return { changed: body(rest, readImage) };
    case REMOVED:
      return { removed: body(rest, readImage) };
    case LISTED:
      return "listed";
    case UNSUPPORTED:
      return "unsupported";
    case ERROR:
      return { error: readError(rest) };
    case ALREADY_OPEN:
      return "already_open";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}

/** What this frame tells a listing — a `Change` — or `null` for the answers that end the scope. */
export function change(frame: Frame): Change<Image> | null {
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

/** The frame a `Change` is: `Frame::from(change)`. */
export function fromChange(change: Change<Image>): Frame {
  switch (change.kind) {
    case "added":
      return { added: change.item };
    case "changed":
      return { changed: change.item };
    case "removed":
      return { removed: change.item };
    case "listed":
      return "listed";
  }
}
