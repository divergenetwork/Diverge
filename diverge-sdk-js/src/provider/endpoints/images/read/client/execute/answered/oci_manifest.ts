// The manifest answer, read.

import type { Answered } from "../../../../../containers/client/answered.js";
import type { Manifest } from "../../../../../../client/oci_store.js";
import * as response from "../../../../../../../shared/containers/oci/manifest/response/frame.js";

/** The one frame of a manifest channel: the media type and the bytes, as the store holds a manifest. */
export const OciManifest: Answered<Manifest, never> = (payload) => {
  const frame = response.decode(payload);
  return { item: { media_type: frame.media_type, body: frame.body } };
};
