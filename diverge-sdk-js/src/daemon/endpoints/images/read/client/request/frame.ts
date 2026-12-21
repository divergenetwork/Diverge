// Asking the daemon for an image's bytes.

import { z } from "zod";
import { json, tagged, skipEmpty } from "../../../../../../wire/encode.js";
import { Identity } from "../../../../../../shared/identity.js";
import { Relay } from "../../../../../../shared/relay.js";
import { Via } from "../../../../../../shared/via.js";
import { Image } from "../../../../../../shared/containers/request/image.js";

/**
 * Open a read scope on the daemon: the question whether it can supply
 * the ONE image this request names, and, where it can, a scope to ask
 * on channels for that image's manifests, blobs and proof.
 */
export const Frame = z.object({
  /** The image: its digest, and the references its bytes may be fetched under. */
  image: Image,
  /**
   * The platforms wanted of the image: one or more, each once, each a
   * platform string such as `linux/amd64`. The daemon looks until it
   * has found a source for every one, and reports no platform that is
   * not among them. Absent, any platform will do: the first source
   * that can supply anything of the image ends the looking.
   */
  platforms: z.array(z.string()).min(1).optional(),
  /**
   * The remote daemons the daemon does not ask, by the identities they
   * answer as. A daemon asking another sends every identity it was
   * itself told to ignore, and its own. Absent, none.
   */
  ignore: skipEmpty(z.array(Identity)),
  /** Served by another daemon: see `Relay`. Absent, served here. */
  relay: Relay.optional(),
  /** Asked for others: see `Via`. Absent, the account asks for itself. */
  via: Via.optional(),
});
export type Frame = z.infer<typeof Frame>;

/** This frame's tag among the scope-opening requests: one byte at the front of the payload. */
const TAG = 145;

/** The payload: the tag, then the frame as JSON, as every request of the daemon's is. */
export function encode(frame: Frame): Uint8Array {
  return tagged(TAG, json(Frame, frame));
}
