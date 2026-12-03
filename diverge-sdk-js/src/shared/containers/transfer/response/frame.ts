// The file landed.

/**
 * The file landed. It carries nothing, because saying so IS the whole
 * message — no members, and no bytes on the wire either. The endpoints
 * that allow it to fail wrap this in a frame of their own, whose tag
 * does the discriminating. A partial one leaves nothing at the
 * destination: the path holds the old file, then nothing, then the new
 * one — never a prefix of the new one.
 */
export type Frame = null;

/** No bytes. */
export function encode(_frame: Frame): Uint8Array {
  return new Uint8Array(0);
}

/** Whatever bytes arrive are ignored: a peer that sent some knows something this version does not. */
export function decode(_bytes: Uint8Array): Frame {
  return null;
}
