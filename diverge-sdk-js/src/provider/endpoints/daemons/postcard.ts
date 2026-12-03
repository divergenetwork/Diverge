// The postcard forms the daemons family's frames share: an identity,
// and an IP address. Not a barrel's: the frames import it by path, as
// a Rust frame calls `postcard` on the type it holds.
//
// The rules, as serde's postcard writes them:
//
// 1. An `Identity` is its two strings in order, `issuer` then
//    `subject`, each a varint length and its UTF-8.
// 2. An `IpAddr` is not human-readable here, so it is an enum: the
//    variant's index as a varint, `0` for V4 and `1` for V6, then the
//    address's octets as they are, four or sixteen, with no length.
//    As JSON it is the address's text, as Rust's `Display` writes it.

import type { Identity } from "../../../shared/identity.js";
import { Writer, type Reader } from "../postcard.js";

/** An identity, postcard: `issuer`, then `subject`. */
export function writeIdentity(writer: Writer, identity: Identity): void {
  writer.string(identity.issuer).string(identity.subject);
}

/** An identity out of postcard. */
export function readIdentity(reader: Reader): Identity {
  const issuer = reader.string();
  const subject = reader.string();
  return { issuer, subject };
}

/**
 * How many bytes `identity` takes as postcard: where what follows it
 * begins, in a payload that runs an identity into raw bytes.
 * Postcard's varints have one form for each value, so the identity
 * written again is as long as the identity read.
 */
export function identityLength(identity: Identity): number {
  const writer = new Writer();
  writeIdentity(writer, identity);
  return writer.finish().length;
}

/** An IP address, postcard: the variant's index, then its octets. */
export function writeIp(writer: Writer, ip: string): void {
  const octets = ipOctets(ip);
  writer.varint(octets.length === 4 ? 0 : 1).raw(octets);
}

/** An IP address out of postcard, as its text. */
export function readIp(reader: Reader): string {
  const variant = reader.varint();
  if (variant === 0) {
    return ipText(reader.raw(4));
  }
  if (variant === 1) {
    return ipText(reader.raw(16));
  }
  throw new RangeError(`no IP address variant ${variant}`);
}

/** The four octets of an IPv4 address's text, or `undefined` where it is none. */
function v4(text: string): number[] | undefined {
  const parts = text.split(".");
  if (parts.length !== 4 || !parts.every((part) => /^(0|[1-9][0-9]{0,2})$/.test(part) && Number(part) <= 255)) {
    return undefined;
  }
  return parts.map(Number);
}

/** The octets of an address's text: four for IPv4, sixteen for IPv6. Text that is neither throws. */
export function ipOctets(text: string): Uint8Array {
  const four = v4(text);
  if (four !== undefined) {
    return Uint8Array.from(four);
  }
  const fail = () => new RangeError(`not an IP address: ${text}`);
  let groups: number[] = [];
  let head = text;
  let tail: number[] = [];
  // A trailing IPv4 part is the last two groups.
  const lastColon = text.lastIndexOf(":");
  if (lastColon >= 0 && text.slice(lastColon + 1).includes(".")) {
    const embedded = v4(text.slice(lastColon + 1));
    if (embedded === undefined) {
      throw fail();
    }
    tail = [(embedded[0] as number) * 256 + (embedded[1] as number), (embedded[2] as number) * 256 + (embedded[3] as number)];
    head = text.slice(0, lastColon + 1);
    if (head.endsWith(":") && !head.endsWith("::")) {
      head = head.slice(0, -1);
    }
  }
  const parse = (part: string): number[] =>
    part === ""
      ? []
      : part.split(":").map((group) => {
          if (!/^[0-9a-fA-F]{1,4}$/.test(group)) {
            throw fail();
          }
          return parseInt(group, 16);
        });
  const halves = head.split("::");
  if (halves.length > 2) {
    throw fail();
  }
  if (halves.length === 2) {
    const left = parse(halves[0] as string);
    const right = parse(halves[1] as string);
    const missing = 8 - left.length - right.length - tail.length;
    if (missing < 1) {
      throw fail();
    }
    groups = [...left, ...new Array<number>(missing).fill(0), ...right, ...tail];
  } else {
    groups = [...parse(head), ...tail];
  }
  if (groups.length !== 8) {
    throw fail();
  }
  const out = new Uint8Array(16);
  groups.forEach((group, i) => {
    out[2 * i] = group >> 8;
    out[2 * i + 1] = group & 0xff;
  });
  return out;
}

/**
 * The text of an address's octets, as Rust's `Display` writes it:
 * dotted for IPv4; for IPv6, lowercase hexadecimal groups with the
 * longest run of two or more zero groups, the first of equals,
 * written `::`, and an IPv4-mapped address as `::ffff:` and dotted.
 */
export function ipText(octets: Uint8Array): string {
  if (octets.length === 4) {
    return Array.from(octets).join(".");
  }
  const groups: number[] = [];
  for (let i = 0; i < 8; i += 1) {
    groups.push(((octets[2 * i] as number) << 8) | (octets[2 * i + 1] as number));
  }
  if (groups.slice(0, 5).every((group) => group === 0) && groups[5] === 0xffff) {
    return `::ffff:${Array.from(octets.subarray(12)).join(".")}`;
  }
  let bestStart = -1;
  let bestLength = 0;
  for (let i = 0; i < 8; ) {
    if (groups[i] !== 0) {
      i += 1;
      continue;
    }
    let j = i;
    while (j < 8 && groups[j] === 0) {
      j += 1;
    }
    if (j - i > bestLength) {
      bestStart = i;
      bestLength = j - i;
    }
    i = j;
  }
  const hex = (list: number[]) => list.map((group) => group.toString(16)).join(":");
  if (bestLength < 2) {
    return hex(groups);
  }
  return `${hex(groups.slice(0, bestStart))}::${hex(groups.slice(bestStart + bestLength))}`;
}
