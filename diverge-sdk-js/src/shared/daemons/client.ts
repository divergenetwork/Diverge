// One message of a relayed daemon connection, held.

/**
 * One message the connector sent, held whole and unread: its bytes as the
 * client half wrote them to its connection. The first of a connection
 * are the handshake's frames, in the clear; every one after is a frame
 * sealed under the connection's keys, which nothing between the two
 * daemons can read. A relay forwards them as they are, and this type
 * says nothing of what they hold.
 */
export type Owned = Uint8Array;

/** The message `bytes` are, copied. */
export function of(bytes: Uint8Array): Owned {
  return bytes.slice();
}

/** The message's bytes, as they are. */
export function encode(owned: Owned): Uint8Array {
  return owned;
}

/** The message, as its bytes are. */
export function decode(bytes: Uint8Array): Owned {
  return bytes;
}
