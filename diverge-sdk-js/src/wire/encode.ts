// How a type becomes a payload's bytes.
//
// A payload is never sent alone: it goes out behind a nine-byte
// header, and what an endpoint's `encode` hands back is the payload
// alone. Nearly every payload of the daemon's is one tag byte and
// then JSON, which is what these helpers write; the filetree's
// postcard has its own module.

/** An encoder: a value to the payload bytes that carry it. */
export type Encode<T> = (value: T) => Uint8Array;

const ENCODER = new TextEncoder();

/** `text` as UTF-8. */
export function utf8(text: string): Uint8Array {
  return ENCODER.encode(text);
}

/** `value` as compact JSON, in UTF-8. */
export function json(value: unknown): Uint8Array {
  return ENCODER.encode(JSON.stringify(value));
}

/**
 * One tag byte, then `body` — or the tag alone for a variant that
 * carries nothing. The shape of every tagged payload on the wire.
 */
export function tagged(tag: number, body?: Uint8Array): Uint8Array {
  if (body === undefined) {
    return Uint8Array.of(tag);
  }
  const out = new Uint8Array(1 + body.length);
  out[0] = tag;
  out.set(body, 1);
  return out;
}

/**
 * Where a payload writes itself: a buffer that can only be APPENDED
 * to. A frame's header is written first and its payload appended
 * behind it, and nothing on this surface can reach a byte that was
 * already there — no indexing, no clearing, no truncating. It grows as
 * it is written, since a payload's encoded length is not known until
 * it is encoded.
 */
export class Writer {
  #buffer: Uint8Array<ArrayBuffer>;
  #length = 0;

  /** An empty writer, with room for `capacity` bytes before it grows. */
  constructor(capacity = 64) {
    this.#buffer = new Uint8Array(Math.max(1, capacity));
  }

  /** Append bytes. */
  extendFromSlice(bytes: Uint8Array): void {
    this.reserve(bytes.length);
    this.#buffer.set(bytes, this.#length);
    this.#length += bytes.length;
  }

  /** Reserve capacity for `additional` more bytes: capacity only, and `len` does not change. */
  reserve(additional: number): void {
    const needed = this.#length + additional;
    if (needed <= this.#buffer.length) {
      return;
    }
    const grown = new Uint8Array(Math.max(needed, 2 * this.#buffer.length));
    grown.set(this.#buffer.subarray(0, this.#length));
    this.#buffer = grown;
  }

  /** How many bytes this writer has appended. */
  len(): number {
    return this.#length;
  }

  /** Whether nothing has been appended yet. */
  isEmpty(): boolean {
    return this.#length === 0;
  }

  /** What was written, copied out. */
  bytes(): Uint8Array {
    return this.#buffer.slice(0, this.#length);
  }
}
