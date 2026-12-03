// What a provider asks for on a write's scope.

/**
 * Send the content: what the provider asks the client for, and the
 * only thing. A write cannot carry its own content, because only a
 * responder can finish a channel, so the bytes travel as responses on
 * a channel the provider opened — once the volume is held, and before
 * anything is written. Nothing at all on the wire: which scope it
 * arrived on says which write.
 */
export type Frame = null;

/** No bytes. */
export function encode(_frame: Frame = null): Uint8Array {
  return new Uint8Array(0);
}

/** Whatever bytes arrive are ignored. */
export function decode(_bytes: Uint8Array): Frame {
  return null;
}
