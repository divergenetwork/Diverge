// What a client's channel request frame carries on an expose run
// scope.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { scope, type Cancels } from "../../../../../../wire/cancel.js";

/**
 * What the connector asks the provider for while it exposes. A
 * payload leads with one byte saying which, and the rest is that
 * variant's own bytes.
 *
 * | tag | asks for |
 * |-----|----------|
 * | `0` | `request`: the connector's half of a request the provider forwarded, quoting its id as four bytes, big-endian. What comes back is the request's body — its `body` frames, then its `end` — and then the finish; a finish no `end` precedes is the caller gone. An id that names no request in flight, or one whose half is open already, is finished at once with no response |
 * | `1` | `cancel`: carries nothing; the scope's cancel — it needs no room, the provider acts on it where it arrives and answers its channel with a bare finish; the scope finishes, the exposure ends, and every request in flight on it is dropped |
 */
export type Frame = { readonly request: number } | "cancel";

/** Tag for `request`. */
const REQUEST = 0;
/** Tag for `cancel`. */
const CANCEL = 1;
/** The bytes an id occupies. */
const REQUEST_ID_LEN = 4;

/** What the request says of cancels: `cancel` ends its scope, and none of its channels is cancelled apart from it. */
export const CANCELS: Cancels = scope(CANCEL);

/** The tag, then the id's four bytes, or nothing. */
export function encode(frame: Frame): Uint8Array {
  if (frame === "cancel") {
    return Uint8Array.of(CANCEL);
  }
  const out = new Uint8Array(1 + REQUEST_ID_LEN);
  out[0] = REQUEST;
  new DataView(out.buffer).setUint32(1, frame.request, false);
  return out;
}

/** The frame out of its payload: an id not four bytes is the `body` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case REQUEST:
      if (rest.length !== REQUEST_ID_LEN) {
        throw new DecodeError("body");
      }
      return { request: new DataView(rest.buffer, rest.byteOffset, rest.byteLength).getUint32(0, false) };
    case CANCEL:
      return "cancel";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}
