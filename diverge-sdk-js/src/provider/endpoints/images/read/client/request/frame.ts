// What a client's request frame carries for a read scope.

import { DecodeError, splitTag } from "../../../../../../wire/decode.js";
import { tagged } from "../../../../../../wire/encode.js";
import * as has from "../../../../../../shared/containers/oci/has/request/request.js";

/**
 * Open a read scope on a provider: the question whether it can supply
 * the ONE image this request names — the `Image`, its digest and the
 * references under which its bytes may be fetched, as the shared
 * `oci.has` request carries it — and, where it can, a scope to ask on
 * channels for that image's manifests, blobs and proof.
 *
 * The digest is the image's identity and a reference is only a
 * locator. A provider asks a referenced registry only where it is
 * configured with it.
 *
 * The tag, then the shared request's JSON, which is exactly the
 * image's: `{"digest":…,"references":[…]}`, `references` absent when
 * there are none. A newtype in the Rust, so its JSON form is the
 * image's own.
 */
export const Frame = has.Request;
export type Frame = has.Request;

/** This frame's tag among the scope-opening requests. See the table in `provider.endpoints`. */
const TAG = 21;

/** The tag, then the image's JSON. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, has.encode(frame));
}

/** The tag checked, then the image parsed. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  if (tag !== TAG) {
    throw new DecodeError("unexpected_tag", tag);
  }
  return has.decode(rest);
}
