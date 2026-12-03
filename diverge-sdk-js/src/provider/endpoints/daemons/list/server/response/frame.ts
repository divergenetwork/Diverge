// What a server's response frame carries for a daemons list.

import { z } from "zod";
import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { Identity } from "../../../../../../shared/identity.js";
import type { Change } from "../../../../../../shared/listing/change.js";
import { Reader, Writer } from "../../../../postcard.js";
import { readIdentity, writeIdentity } from "../../../postcard.js";
import * as listed from "./listed.js";
import { Listed } from "./listed.js";

/**
 * An announced connected identity as it comes to be listed or goes;
 * the word that the listing is whole; the word that one listed came
 * to listen for messages, or stopped; or a refusal. A listing is a
 * stream kept open. A payload leads with one byte saying which, and
 * the rest is the `Listed` as postcard, the `Identity` as postcard,
 * or nothing. The rules:
 *
 * 1. **The snapshot.** First every identity connected to the provider
 *    that holds a `daemons.announce` open, each as `added`.
 * 2. **Listed, once.** Then exactly one `listed`.
 * 3. **Kept.** Then, for the scope's life, an identity whose announce
 *    scope opens as `added`, one whose announce scope ends as
 *    `removed`, as it was added. Nothing is told as changed.
 * 4. **Listening, by the key alone.** An identity listed already whose
 *    `daemons.listen` opens is sent `listening`, one whose listen
 *    closes `not_listening`, each carrying the identity alone.
 * 5. **No end of its own.** The finish follows the caller's cancel or
 *    its connection ending.
 * 6. **The capability.** A provider that does not state `discovery`
 *    sends `unsupported` first and alone, and the finish follows it.
 * 7. **One at a time.** A connection with a daemons list open already
 *    is sent `already_open` first and alone, and the finish follows.
 */
export const Frame = z.union([
  /** An announced identity, listed. Tag `0`. */
  z.strictObject({ added: Listed }),
  /** An identity listed already, as it was added, whose announce scope ended. Tag `1`. */
  z.strictObject({ removed: Listed }),
  /** Every identity announced when the scope opened has been listed. Tag `2`. */
  z.literal("listed"),
  /** An identity listed already came to listen for messages. Tag `3`. */
  z.strictObject({ listening: Identity }),
  /** An identity listed already stopped listening for messages. Tag `4`. */
  z.strictObject({ not_listening: Identity }),
  /** Refused: this connection has a daemons list open already. Tag `5`. */
  z.literal("already_open"),
  /** Refused: the provider does not state the `discovery` capability. Tag `6`. */
  z.literal("unsupported"),
]);
export type Frame = z.infer<typeof Frame>;

const ADDED = 0;
const REMOVED = 1;
const LISTED = 2;
const LISTENING = 3;
const NOT_LISTENING = 4;
const ALREADY_OPEN = 5;
const UNSUPPORTED = 6;

/** The tag, then the variant's postcard, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "listed") {
    return tagged(LISTED);
  }
  if (frame === "already_open") {
    return tagged(ALREADY_OPEN);
  }
  if (frame === "unsupported") {
    return tagged(UNSUPPORTED);
  }
  const writer = new Writer();
  if ("added" in frame) {
    listed.write(writer, frame.added);
    return tagged(ADDED, writer.finish());
  }
  if ("removed" in frame) {
    listed.write(writer, frame.removed);
    return tagged(REMOVED, writer.finish());
  }
  if ("listening" in frame) {
    writeIdentity(writer, frame.listening);
    return tagged(LISTENING, writer.finish());
  }
  writeIdentity(writer, frame.not_listening);
  return tagged(NOT_LISTENING, writer.finish());
}

/** A frame out of its payload: the tag, then what it promised. A tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ADDED:
      return { added: listed.read(new Reader(rest)) };
    case REMOVED:
      return { removed: listed.read(new Reader(rest)) };
    case LISTED:
      return "listed";
    case LISTENING:
      return { listening: readIdentity(new Reader(rest)) };
    case NOT_LISTENING:
      return { not_listening: readIdentity(new Reader(rest)) };
    case ALREADY_OPEN:
      return "already_open";
    case UNSUPPORTED:
      return "unsupported";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}

/**
 * What this frame tells a listing — a `Change`, for `Listing.push` —
 * or `null` where it tells a listing nothing a listing keeps by the
 * item: a listening change, read by the key, or a refusal. None is
 * `changed`.
 */
export function change(frame: Frame): Change<Listed> | null {
  if (frame === "listed") {
    return { kind: "listed" };
  }
  if (typeof frame === "object" && "added" in frame) {
    return { kind: "added", item: frame.added };
  }
  if (typeof frame === "object" && "removed" in frame) {
    return { kind: "removed", item: frame.removed };
  }
  return null;
}
