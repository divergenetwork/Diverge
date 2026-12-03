// One ask a mount makes, owned.

import type * as channel_request from "../../server/channel_request/frame.js";

/**
 * What a mount asks the server for, owned, so it outlives the message
 * it arrived in and is answered whenever the caller answers. No mount
 * id: the scope the ask arrived on is the mount, and the server puts
 * the caller's id back when it relays. The mount's own frame, a
 * `write`'s bytes its own copy rather than a view of the message.
 *
 * | variant | asks for |
 * |---------|----------|
 * | `read` | a piece of a file of the mount: its path inside the mount, empty for a file mount; where the piece starts; how many bytes at most |
 * | `write` | a piece of a file of the mount written in place: the path; where the piece lands; the piece, verbatim |
 * | `list` | a directory of the mount listed; empty for the root |
 * | `remove` | a file or an empty directory of the mount removed |
 * | `rename` | an entry moved within the mount: where it is, and where it goes |
 * | `mkdir` | a directory made in the mount |
 * | `stat` | what an entry of the mount is: kind, size, mode, owner, group and times; empty for the mount itself |
 * | `truncate` | a file of the mount set to a length |
 * | `setattr` | some of an entry's attributes set: which, and to what |
 */
export type Ask = channel_request.Frame;

/** The frame, owned: what a mount's ask becomes once it is read. */
export function fromFrame(frame: channel_request.Frame): Ask {
  return "write" in frame ? { write: { ...frame.write, bytes: frame.write.bytes.slice() } } : frame;
}
