// Asking for a session to be closed.

/**
 * Close the session. It carries nothing: the session it closes is the
 * one its `Sessioned` envelope names, and there is nothing else to say
 * about closing it. It exists anyway, so that a frame naming its
 * exchanges names them all the same way.
 */
export type Request = null;

/** Nothing at all: which channel it arrives on says what it is. */
export function encode(_request: Request): Uint8Array {
  return new Uint8Array(0);
}

/** Whatever bytes are there are ignored rather than rejected, as the notifications request ignores them. */
export function decode(_bytes: Uint8Array): Request {
  return null;
}
