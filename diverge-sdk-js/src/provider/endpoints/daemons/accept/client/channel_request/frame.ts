// What a client's channel request frame carries on an accept scope.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";
import * as daemon from "../../../../../../shared/containers/daemon/request/daemon.js";

/**
 * What the accepting daemon asks the provider for while it accepts.
 * A payload leads with one byte saying which, and the rest is that
 * variant's own bytes.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `connection`: the daemon's half of a connection the provider announced, quoting its id as four bytes, big-endian. What comes back on it is everything the connector sends, one per channel response, and its finish is the connector gone. Opening it is taking the connection; the provider's half finished with nothing is declining it |
 * | `1` | `cancel`: carries nothing; the scope's cancel — it needs no room, the provider acts on it where it arrives and answers its channel with a bare finish; the scope finishes, and every connection relayed on it ends |
 */
export type Frame = { readonly connection: daemon.Daemon } | "cancel";

/** Tag for `connection`. */
const CONNECTION = 0;
/** Tag for `cancel`. */
const CANCEL = 1;

/** What the request says of cancels: `cancel` ends its scope, and none of its channels is cancelled apart from it. */
export const CANCELS: Cancels = scope(CANCEL);

/** The tag, then the connection's four bytes, or nothing. */
export function encode(frame: Frame): Uint8Array {
  return frame === "cancel" ? tagged(CANCEL) : tagged(CONNECTION, daemon.encode(frame.connection));
}

/** The frame out of its payload: an id not four bytes is the `DaemonError`. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case CONNECTION:
      return { connection: daemon.decode(rest) };
    case CANCEL:
      return "cancel";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
