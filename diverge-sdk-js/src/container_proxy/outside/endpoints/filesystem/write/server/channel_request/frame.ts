// What a server's channel request frame carries for a write.

/**
 * Send the content: what the proxy asks the server for, and the only
 * thing. A write cannot carry its own content, because only a
 * responder can finish a channel, so the bytes have to travel as
 * responses on a channel the proxy opened — opened once the request is
 * read, before anything is written.
 *
 * No tag and no id. One thing to ask for needs no discriminant, and a
 * tag byte is that discriminant written on the wire. The provider
 * protocol's counterpart quotes a write id, because there the content
 * channel and the write share a scope with every other write; here
 * the scope IS the write, so a payload is nothing at all.
 */
export type Frame = null;

/** Nothing at all: which scope it arrived on says which write. */
export function encode(_frame: Frame): Uint8Array {
  return new Uint8Array(0);
}

/** Whatever bytes arrive are ignored: a peer that sent some knows something this version does not. */
export function decode(_bytes: Uint8Array): Frame {
  return null;
}
