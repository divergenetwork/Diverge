// Why a manifest frame could not be written.

/**
 * A manifest frame that could not be written: a media type of more
 * bytes than a two-byte length can say, carrying how many there were.
 * Carried rather than truncated, because a length that lies is a
 * frame that reads somebody else's bytes as its own. A frame that
 * could not be read is the shared `DecodeError`.
 */
export class EncodeError extends Error {
  /** Which: the one way. */
  readonly kind: "media_type_length";
  /** How many bytes the media type was. */
  readonly length: number;

  constructor(length: number) {
    super(`manifest media type is ${length} bytes, more than 65535`);
    this.name = "EncodeError";
    this.kind = "media_type_length";
    this.length = length;
  }
}
