// Why the answer could not be read.

/**
 * Which way a has answer is not the byte `0` alone, or the byte `1`
 * and a name: `empty`, no byte at all; `byte`, a first byte that is
 * neither `0` nor `1`; `trailing`, the byte `0` with bytes after it;
 * `name`, the byte `1` with no name after it, or with bytes that are
 * not UTF-8.
 */
export type FrameErrorKind = "empty" | "byte" | "trailing" | "name";

/** A has answer that could not be read. */
export class FrameError extends Error {
  /** Which. */
  readonly kind: FrameErrorKind;
  /** The first byte, for `byte`. */
  readonly byte: number | undefined;

  constructor(kind: FrameErrorKind, byte?: number) {
    super(
      kind === "empty"
        ? "has answer is empty"
        : kind === "byte"
          ? `has answer byte ${byte} is neither 0 nor 1`
          : kind === "trailing"
            ? "has answer 0 has bytes after it"
            : "has answer 1 has no name after it, or one that is not UTF-8",
    );
    this.name = "FrameError";
    this.kind = kind;
    this.byte = byte;
  }
}
