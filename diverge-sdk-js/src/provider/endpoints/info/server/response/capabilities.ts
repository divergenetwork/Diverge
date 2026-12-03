// What a provider does, of everything the specification lets a
// provider do.

import { z } from "zod";
import { ConnectionsCapabilities } from "./connections_capabilities.js";
import { ContainersCapabilities } from "./containers_capabilities.js";
import { ImagesCapabilities } from "./images_capabilities.js";
import type { Mode } from "../../../volumes/mode.js";
import { DiscoveryCapabilities } from "./discovery_capabilities.js";
import { ExposeCapabilities } from "./expose_capabilities.js";
import { MessagesCapabilities } from "./messages_capabilities.js";
import { VolumeCapabilities, kept } from "./volume_capabilities.js";

/**
 * Which of the specification's optional parts this provider serves.
 * Every provider serves every endpoint's wire, but not every
 * provider does everything a request may ask: one runs no
 * containers, one has no Store, one pulls from no registry, one
 * keeps volumes of some modes only, one lists no identities, one relays no daemon connections, one relays no messages, one exposes nothing. Each such part is one member here, and a request past it is
 * not a failure but a refusal the endpoint has a variant of its own
 * for. Flat, and tolerant: a member absent is the capability absent;
 * a member a reader does not know is ignored.
 */
export const Capabilities = z.looseObject({
  /**
   * The provider runs containers, and for which platforms: an object
   * of `platforms`, one or more, each `os/architecture`. A run names
   * no platform; the provider runs one of these that the image has.
   * Absent, it runs none, and each run answers `Unsupported`.
   * `memory_usage` and `disk_usage` each say whether the provider
   * answers that channel of a run with a count of bytes; absent,
   * `false`, and the channel answers `Unsupported`.
   */
  containers: ContainersCapabilities.optional(),
  /**
   * What the provider does with images. `store`: it keeps the Store
   * for its callers, their images by digest, and the object's `build`,
   * an object of the `platforms` it builds for, says whether it builds
   * into it; absent, it keeps none, and every
   * Store endpoint answers `Unsupported`. `registries`: the registries
   * it pulls from, each a host; absent, none.
   */
  images: ImagesCapabilities.optional(),
  /** What may be done with a volume in the `persistent` mode. Absent, the mode is not kept. */
  volumes_persistent: VolumeCapabilities.optional(),
  /** What may be done with a volume in the `ephemeral` mode. */
  volumes_ephemeral: VolumeCapabilities.optional(),
  /** What may be done with a volume in the `read_only` mode. */
  volumes_read_only: VolumeCapabilities.optional(),
  /** The provider lists the identities announced on it. Absent, none is announced or listed, and daemons::announce and daemons::list each answer `Unsupported`. */
  discovery: DiscoveryCapabilities.optional(),
  /** The provider relays daemon connections between the identities connected to it. Absent, it relays none, and daemons::accept and daemons::connect each answer `Unsupported`. */
  connections: ConnectionsCapabilities.optional(),
  /** The provider relays messages between the identities connected to it, at no more than this rate. Absent, it relays none, and daemons::listen and daemons::message each answer `Unsupported`. */
  messages: MessagesCapabilities.optional(),
  /** The provider serves, to the public, what the identities connected to it expose. Absent, it exposes nothing, and expose::url and expose::run each answer `Unsupported`. */
  expose: ExposeCapabilities.optional(),
});
export type Capabilities = z.infer<typeof Capabilities>;

/** Whether the provider keeps volumes at all: any mode among the three. `false` is every volume endpoint answering `Unsupported`. */
export function volumes(capabilities: Capabilities): boolean {
  return [capabilities.volumes_persistent, capabilities.volumes_ephemeral, capabilities.volumes_read_only].some(
    (mode) => mode !== undefined && kept(mode),
  );
}

/**
 * What may be done with a volume of `mode` here: `undefined` for a
 * mode the provider keeps no volumes in — its object absent, or every
 * member `false`.
 */
export function volume(capabilities: Capabilities, mode: Mode): VolumeCapabilities | undefined {
  const object =
    mode === "persistent"
      ? capabilities.volumes_persistent
      : mode === "ephemeral"
        ? capabilities.volumes_ephemeral
        : capabilities.volumes_read_only;
  return object !== undefined && kept(object) ? object : undefined;
}
