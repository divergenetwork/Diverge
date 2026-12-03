// The byte `0`, or the byte `1` and a name.

import { z } from "zod";
import { FrameError } from "./error.js";

/**
 * Whether the caller holds the image, and under what repository path:
 * the byte `0` and nothing after it when it does not; the byte `1`
 * followed by the path as UTF-8 when it does.
 *
 * The path is a label, and nothing more: a runtime pulls
 * `<registry>/<repository>/<name>@<digest>`, and `name` is this, for
 * the one pull it is answered for. The provider never stores it and
 * identifies nothing by it. A name that is empty is not a name: it
 * encodes as not held.
 */
export const Frame = z.object({
  /** The repository path the image is held under, or `null` for not held. */
  name: z.string().nullable(),
});
export type Frame = z.infer<typeof Frame>;

const DECODER = new TextDecoder("utf-8", { fatal: true });

/** The frame as its bytes: `0`, or `1` and the name. */
export function encode(frame: Frame): Uint8Array {
  if (frame.name === null || frame.name === "") {
    return Uint8Array.of(0);
  }
  const name = new TextEncoder().encode(frame.name);
  const out = new Uint8Array(1 + name.length);
  out[0] = 1;
  out.set(name, 1);
  return out;
}

/** A frame out of its bytes; anything else is a `FrameError`. */
export function decode(bytes: Uint8Array): Frame {
  const first = bytes[0];
  if (first === undefined) {
    throw new FrameError("empty");
  }
  if (first === 0) {
    if (bytes.length > 1) {
      throw new FrameError("trailing");
    }
    return { name: null };
  }
  if (first === 1) {
    if (bytes.length === 1) {
      throw new FrameError("name");
    }
    try {
      return { name: DECODER.decode(bytes.subarray(1)) };
    } catch {
      throw new FrameError("name");
    }
  }
  throw new FrameError("byte", first);
}
