// What a provider does with images.

import { z } from "zod";
import { some } from "../../../../../shared/platform.js";
import { skipEmpty } from "../../../../../wire/encode.js";

/**
 * The provider builds, and the platforms it builds for. The object
 * being there is the capability; its list names one or more, each
 * once — the platforms a build may be asked for, which need not be
 * the platforms `containers` runs.
 */
export const BuildCapabilities = z.looseObject({
  /** The platforms the provider builds for: one or more, each once. */
  platforms: some,
});
export type BuildCapabilities = z.infer<typeof BuildCapabilities>;

/**
 * What a provider's Store does beyond being kept. The Store itself —
 * listing it, pushing into it, merging and publishing what is in it,
 * and deleting from it — is this object being there at all.
 */
export const StoreCapabilities = z.looseObject({
  /**
   * The provider builds into the Store, and for which platforms: it
   * answers `images.build`. Absent, a build answers `Unsupported`,
   * the first and only response of its scope, and nothing is built;
   * every other endpoint of the Store is served as it is with the
   * object there.
   */
  build: BuildCapabilities.optional(),
});
export type StoreCapabilities = z.infer<typeof StoreCapabilities>;

/**
 * What the provider does with images: whether it keeps the Store,
 * what the Store does, and the registries it pulls from. A provider
 * that does nothing with images sends no object, or an empty one.
 */
export const ImagesCapabilities = z.looseObject({
  /**
   * The provider keeps the Store for its callers, and what its Store
   * does: see `StoreCapabilities`. With the object there — whatever
   * its members — the provider answers `images.list`, `stat`, `push`
   * and `delete`, and `images.read` looks in it first. Absent, each of
   * the four answers `Unsupported`, as `images.build` does, and `read`
   * answers `Unsupported` when `registries` is empty as well.
   */
  store: StoreCapabilities.optional(),
  /** The registries the provider pulls from, each a host. Absent, none. */
  registries: skipEmpty(z.array(z.string())),
});
export type ImagesCapabilities = z.infer<typeof ImagesCapabilities>;

/** Whether the provider builds: it keeps a Store, and its Store builds. */
export function builds(images: ImagesCapabilities): boolean {
  return images.store?.build !== undefined;
}
