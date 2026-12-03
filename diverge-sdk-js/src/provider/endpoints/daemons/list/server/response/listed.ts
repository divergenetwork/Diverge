// One announced connected identity, its announcement, and where its
// connection is.

import { z } from "zod";
import { Identity } from "../../../../../../shared/identity.js";
import { Description } from "../../../../../../shared/description.js";
import type { Key } from "../../../../../../shared/listing/keyed.js";
import type { Reader, Writer } from "../../../../postcard.js";
import { readIdentity, readIp, writeIdentity, writeIp } from "../../../postcard.js";

/**
 * An identity connected to the provider that holds a
 * `daemons.announce` open, the announcement that scope carries, and
 * where its connection is. Every member but `listening` is fixed for
 * as long as the identity is listed: `ip` and `address` are the
 * connection's, `announcement` the announce scope's; an identity that
 * announces again is removed and added anew.
 *
 * On the wire it is postcard, in member order; as JSON, the object.
 */
export const Listed = z.object({
  /** The identity, connected and announced. The listing's key. */
  identity: Identity,
  /** What the identity's announce scope says of it; `null` where it says nothing. */
  announcement: Description.nullable(),
  /** The peer address the provider sees the identity's connection come from. */
  ip: z.union([z.ipv4(), z.ipv6()]),
  /** Where the identity can be dialed, where its connection says so; `null` where it does not. */
  address: z.string().nullable(),
  /** Whether the identity holds a `daemons.listen` open: whether a message sent it can be delivered. */
  listening: z.boolean(),
});
export type Listed = z.infer<typeof Listed>;

/** What tells one listed item from another: its identity. */
export function key(listed: Listed): Key {
  return { issuer: listed.identity.issuer, subject: listed.identity.subject };
}

/** The record, postcard, member by member. */
export function write(writer: Writer, listed: Listed): void {
  writeIdentity(writer, listed.identity);
  writer.option(listed.announcement, (w, text) => w.string(text));
  writeIp(writer, listed.ip);
  writer.option(listed.address, (w, text) => w.string(text));
  writer.bool(listed.listening);
}

/** The record out of postcard. */
export function read(reader: Reader): Listed {
  const identity = readIdentity(reader);
  const announcement = reader.option((r) => r.string());
  const ip = readIp(reader);
  const address = reader.option((r) => r.string());
  const listening = reader.bool();
  return Listed.parse({ identity, announcement, ip, address, listening });
}
