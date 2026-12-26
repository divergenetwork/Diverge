// What a provider does with images.

import { z } from "zod";
import { skipEmpty } from "../../../../../wire/encode.js";

/**
 * What a provider's Store does beyond being kept: nothing yet. The
 * Store itself — listing it, pushing into it, merging and publishing
 * what is in it, and deleting from it — is this object being there at
 * all.
 */
export const StoreCapabilities = z.looseObject({});
export type StoreCapabilities = z.infer<typeof StoreCapabilities>;

/**
 * What the provider does with images: whether it keeps the Store,
 * what the Store does, and the registries it pulls from. A provider
 * that does nothing with images sends no object, or an empty one.
 */
export const ImagesCapabilities = z.looseObject({
  /**
   * The provider keeps the Store for its callers: see `StoreCapabilities`. With
   * the object there the provider answers `images.list`, `stat`, `push` and
   * `delete`, and `images.read` looks in it first. Absent, each of the four
   * answers `Unsupported`, and `read` answers `Unsupported` when `registries`
   * is empty as well.
   */
  store: StoreCapabilities.optional(),
  /** The registries the provider pulls from, each a host. Absent, none. */
  registries: skipEmpty(z.array(z.string())),
});
export type ImagesCapabilities = z.infer<typeof ImagesCapabilities>;
