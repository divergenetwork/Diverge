// The files and directories a caller serves live into a container.

import type { Attrs } from "../../shared/containers/fuse/setattr/attrs.js";
import type { Refused } from "../../shared/containers/fuse/ack/refused.js";
import type { Stat } from "../../shared/containers/fuse/stat/stat.js";
import type { Listed } from "../../shared/containers/fuse/listed.js";

export type { Listed } from "../../shared/containers/fuse/listed.js";

/**
 * The caller's side of `shared.containers.fuse`: what stands behind
 * every FUSE mount the caller named, answered by the mount's id and an
 * entry's path relative to the mount root — empty for a file mount and
 * for a directory mount's root.
 *
 * Nothing is buffered. A `read` is one piece at an offset, a `write`
 * lands one piece in place, a `truncate` sets the length, and the
 * caller's storage changes as the asks arrive. What an entry IS is a
 * `stat`, asked far more often than the bytes, so it must not cost
 * them; `setattr` changes the attributes a program may.
 *
 * A thrown error from a `read`, a `list` or a `stat` is the text the
 * wire's error carries (its message, or the thrown value as a
 * string). `undefined` from `read` and from `stat` is a file the
 * caller holds nothing for yet (it reads as empty, and the first write
 * makes it), or an entry that is not there; from `list` it is no such
 * directory. A mutation resolves `undefined` when made, or a
 * `Refused`: `read_only` when the volume behind the mount is read
 * only, or the error in words. Nothing else refuses one on the
 * caller's behalf.
 */
export interface FuseServer {
  /** What the entry is, how long, whose, with what mode, and when; or `undefined` for one not held. */
  stat(id: string, path: string): Promise<Stat | undefined>;
  /** At most `length` bytes of the file from `offset` — fewer at the end, none at or past it — or `undefined` for a file not held. */
  read(id: string, path: string, offset: number, length: number): Promise<Uint8Array | undefined>;
  /** The piece landed in place at `offset`; the file made if absent and extended with zeros to the offset if short. */
  write(id: string, path: string, offset: number, bytes: Uint8Array): Promise<Refused | undefined>;
  /** The file set to `size` bytes, cut or extended with zeros; made if absent. */
  truncate(id: string, path: string, size: number): Promise<Refused | undefined>;
  /** The attributes set that `attrs` sets, the rest left; a caller with no owners to speak of answers ok and keeps what it has. */
  setattr(id: string, path: string, attrs: Attrs): Promise<Refused | undefined>;
  /** The directory's entries — names and kinds — or `undefined` for no such directory. */
  list(id: string, path: string): Promise<readonly Listed[] | undefined>;
  /** A file or an empty directory, removed; a non-empty directory is the caller's to refuse. */
  remove(id: string, path: string): Promise<Refused | undefined>;
  /** An entry moved within the mount, replacing a file at `to`; a directory at `to` is the caller's to refuse. */
  rename(id: string, from: string, to: string): Promise<Refused | undefined>;
  /** A directory made under an existing one. */
  mkdir(id: string, path: string): Promise<Refused | undefined>;
}
