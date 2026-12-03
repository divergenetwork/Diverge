// What a caller holds of an image it asked a provider to run.

import type { Image } from "../../shared/containers/request/image.js";
import type * as prove from "../../shared/containers/oci/prove/request/request.js";

/** A manifest, as the store holds it: its media type and its bytes. */
export interface Manifest {
  /** The manifest's media type, as the registry would have said it. */
  readonly media_type: string;
  /** The manifest, verbatim. */
  readonly body: Uint8Array;
}

/**
 * A store of manifests and blobs indexed by digest — what an image is
 * once it has been saved anywhere, and what a caller has when it holds
 * an image it asks a provider to run.
 *
 * Every method receives the image it is asked about. A provider that
 * would take a run's image from the caller asks first whether the
 * caller holds it, then asks by digest for whatever its registry's
 * store does not hold, and last asks the caller to prove it holds the
 * image, over `shared.containers.oci`. A manifest or a blob is asked
 * by digest alone on the wire; the image it belongs to is the run's,
 * or the push's, and the executor hands it over beside the digest.
 *
 * The caller needs no HTTP at all: it answers a manifest whole and a
 * blob as pieces, and answers `undefined` for a digest it does not
 * hold — which the executor sends as the empty finish, the wire's
 * "could not serve". There is no error vocabulary on this exchange; a
 * store that cannot read what it holds answers as if it did not.
 *
 * A caller need not hold the bytes itself: one whose image another
 * provider can supply answers from an `images.read` scope it holds
 * there for the image. The provider asking never learns the
 * difference.
 */
export interface OciStore {
  /** Whether `image` is held — its manifest under its digest — and the repository path it is held under; `undefined` for one not held. */
  holds(image: Image): Promise<string | undefined>;
  /** The manifest under `digest`, of `image`, or `undefined` for one not held. */
  manifest(image: Image, digest: string): Promise<Manifest | undefined>;
  /** The blob under `digest`, of `image`, as pieces in order — the executor re-splits them at `CHUNK_SIZE` — or `undefined` for one not held. */
  blob(image: Image, digest: string): Promise<AsyncIterable<Uint8Array> | undefined>;
  /**
   * The proof that `image` is held: `SHA-256(nonce ‖ D)` over it, with
   * the request's `platform` where its digest names an index, exactly
   * as `shared.containers.oci.prove` defines `D` (its `Prover` computes
   * it); `undefined` for an image not held whole.
   */
  prove(image: Image, request: prove.Request): Promise<Uint8Array | undefined>;
}
