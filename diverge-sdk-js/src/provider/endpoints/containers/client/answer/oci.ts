// Whether the caller holds an image, its manifest and blobs, and the
// proof that it holds it, from the caller's store.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { OciStore } from "../../../../client/oci_store.js";
import * as has_response from "../../../../../shared/containers/oci/has/response/frame.js";
import * as manifest_response from "../../../../../shared/containers/oci/manifest/response/frame.js";
import type * as prove_request from "../../../../../shared/containers/oci/prove/request/request.js";
import type { Image } from "../../../../../shared/containers/request/image.js";
import { encoded } from "../encoders.js";
import { finish, respond, respondPieces } from "./send.js";

/** One frame — not held, or held under a name — then the finish. `image` is the one the ask names. */
export async function has(handle: Handle, scope: number, channel: number, image: Image, store: OciStore): Promise<void> {
  const name = await store.holds(image);
  await respond(handle, scope, channel, encoded(has_response.encode, { name: name ?? null }));
  await finish(handle, scope, channel);
}

/** One frame — the manifest's media type and bytes — then the finish; the empty finish for a digest the store does not hold. `image` is the scope's own. */
export async function manifest(handle: Handle, scope: number, channel: number, image: Image, digest: string, store: OciStore): Promise<void> {
  const held = await store.manifest(image, digest);
  if (held !== undefined) {
    await respond(handle, scope, channel, encoded(manifest_response.encode, { media_type: held.media_type, body: held.body }));
  }
  await finish(handle, scope, channel);
}

/** One frame — the 32 bytes of the proof — then the finish; the empty finish for an image the store does not hold. */
export async function prove(handle: Handle, scope: number, channel: number, image: Image, request: prove_request.Request, store: OciStore): Promise<void> {
  const proof = await store.prove(image, request);
  if (proof !== undefined) {
    await respond(handle, scope, channel, proof.length === 32 ? proof : undefined);
  }
  await finish(handle, scope, channel);
}

/** The blob's pieces, each split at the chunk size, then the finish; the empty finish for a digest the store does not hold. */
export async function blob(handle: Handle, scope: number, channel: number, image: Image, digest: string, store: OciStore): Promise<void> {
  const pieces = await store.blob(image, digest);
  if (pieces !== undefined) {
    for await (const piece of pieces) {
      // A blob's frame is its bytes, verbatim.
      await respondPieces(handle, scope, channel, piece, (body) => body);
    }
  }
  await finish(handle, scope, channel);
}
