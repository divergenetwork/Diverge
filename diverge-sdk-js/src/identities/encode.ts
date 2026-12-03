// A name, as a folder's or a file's.

/** The names Windows reserves for devices, whatever follows them after a dot and in any case. */
const DEVICES = ["CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"];

/** Whether `byte` is left as it is: a letter, a digit, `-`, `.`, `_` or `~`. */
function unreserved(byte: number): boolean {
  return (byte >= 0x30 && byte <= 0x39) || (byte >= 0x41 && byte <= 0x5a) || (byte >= 0x61 && byte <= 0x7a) || byte === 0x2d || byte === 0x2e || byte === 0x5f || byte === 0x7e;
}

/** `byte` as `%XX`, the hex uppercase. */
function escaped(byte: number): string {
  return `%${byte.toString(16).toUpperCase().padStart(2, "0")}`;
}

/**
 * `name` as a folder or a file may be named on every platform, and
 * read back by `decode`, byte for byte as the Rust encodes it:
 *
 * 1. Every byte of its UTF-8 but `A–Z a–z 0–9 - . _ ~` is `%XX`, the
 *    hex uppercase.
 * 2. A name that would then be `.` or `..`, or begin with a Windows
 *    device name — before a dot or alone, in any case — has its first
 *    character encoded too.
 * 3. A trailing `.`, which Windows drops from a name, is encoded.
 */
export function encode(name: string): string {
  let encoded = "";
  for (const byte of new TextEncoder().encode(name)) {
    encoded += unreserved(byte) ? String.fromCharCode(byte) : escaped(byte);
  }
  const stem = encoded.split(".")[0] ?? "";
  const device = DEVICES.some((each) => each.toLowerCase() === stem.toLowerCase());
  if (encoded === "." || encoded === ".." || device) {
    encoded = escaped(encoded.charCodeAt(0)) + encoded.slice(1);
  }
  if (encoded.endsWith(".")) {
    encoded = `${encoded.slice(0, -1)}%2E`;
  }
  return encoded;
}

/**
 * The name `encoded` was made from, or `null` when it is not one
 * `encode` made: escapes that are not UTF-8. A `%` not followed by two
 * hex digits is kept as it is, as the Rust's decoding keeps it.
 */
export function decode(encoded: string): string | null {
  const source = new TextEncoder().encode(encoded);
  const bytes: number[] = [];
  for (let at = 0; at < source.length; at++) {
    const byte = source[at] as number;
    if (byte === 0x25 && at + 2 < source.length && hex(source[at + 1]) !== null && hex(source[at + 2]) !== null) {
      bytes.push(((hex(source[at + 1]) as number) << 4) | (hex(source[at + 2]) as number));
      at += 2;
    } else {
      bytes.push(byte);
    }
  }
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(new Uint8Array(bytes));
  } catch {
    return null;
  }
}

/** The value of the hex digit `byte`, or `null`. */
function hex(byte: number | undefined): number | null {
  if (byte === undefined) {
    return null;
  }
  if (byte >= 0x30 && byte <= 0x39) {
    return byte - 0x30;
  }
  if (byte >= 0x41 && byte <= 0x46) {
    return byte - 0x37;
  }
  if (byte >= 0x61 && byte <= 0x66) {
    return byte - 0x57;
  }
  return null;
}
