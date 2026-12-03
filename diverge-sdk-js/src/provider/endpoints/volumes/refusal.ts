// The refusals the handlers answer on their own, without asking the
// manager, and that no endpoint has a frame of its own for: a name
// the caller has no volume by, a path that is not one of names, and a
// write whose content did not arrive whole. A volume that something
// holds is every endpoint's own variant — `mounted`, `fuse_served`
// and `held` on each, and the run's `VolumeHeld`, `VolumeMounted` and
// `VolumeFuseServed` — and no error here.

import type { Error } from "../../../shared/error.js";

/**
 * The error for a name the caller has no volume by.
 *
 * ```json
 * {"kind":"volume","error":"no volume named `work`"}
 * ```
 */
export function unknown(name: string): Error {
  return { kind: "volume", error: `no volume named \`${name}\`` };
}

/**
 * The error for a path with a component that is not a name — empty,
 * `.`, `..`, or holding a `/` or a NUL. What a read, a write and a
 * filetree answer before looking, since a provider descends names and
 * never resolves a path.
 *
 * ```json
 * {"kind":"path","error":"`a/../b` is not a path of names"}
 * ```
 */
export function path(components: readonly string[]): Error {
  return { kind: "path", error: `\`${components.join("/")}\` is not a path of names` };
}

/**
 * The error for an empty path where a file is named: a read and a
 * write name a file, and the root is not one.
 *
 * ```json
 * {"kind":"path","error":"the root is not a file"}
 * ```
 */
export function root(): Error {
  return { kind: "path", error: "the root is not a file" };
}

/**
 * The error for a write's content channel that ended without its
 * finish — the connection went first — so the content is not known to
 * be whole, and the write is abandoned.
 *
 * ```json
 * {"kind":"content","error":"the content ended before its finish"}
 * ```
 */
export function unfinished(): Error {
  return { kind: "content", error: "the content ended before its finish" };
}

/**
 * The error for a frame on a write's content channel that will not
 * decode: the write is abandoned. `error` is shown as its message, or
 * as itself.
 *
 * ```json
 * {"kind":"content","error":"a content frame did not decode: …"}
 * ```
 */
export function content(error: unknown): Error {
  const shown = error instanceof globalThis.Error ? error.message : String(error);
  return { kind: "content", error: `a content frame did not decode: ${shown}` };
}
