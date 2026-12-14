// One tool template: what an agent's program declares as a
// dependency, and what a daemon makes a tool from.

import { z } from "zod";
import { FuseMount } from "../../../daemon/endpoints/agents/create/client/request/fuse_mount.js";
import { Provider } from "../../../daemon/endpoints/agents/create/client/request/provider.js";
import { Expose } from "../../../daemon/expose/expose.js";
import { hashedMounts, hashedProvider } from "../../../daemon/template/template.js";
import { sha256 } from "../../canonical/index.js";
import { Image, hashed as hashedImage } from "../request/image.js";
import { Mount } from "./mount.js";
import { skipEmpty } from "../../../wire/encode.js";

/**
 * One tool container, as a template: everything the caller needs to
 * deploy it that the tool's image does not say for itself, as fields
 * and not as words. An agent's program declares one for each tool it
 * depends on, and it is the daemon's tool template — what a
 * `tools.templates.create` makes and an agent's record lists by id —
 * one shape and one id either way. A tool container depends on
 * nothing. The image is a tool's, and its own document says how the
 * tool is kept running, how far it is shared, and the memory and the
 * disk it needs. Here: the image, what the container is given beyond
 * what the image needs, the arguments, and two kinds of mount, of
 * which a template may name both. The caller's volumes — a provider
 * with its volume mounts, and FUSE mounts of providers' volumes — are
 * named of an image of any mode and scope and are checked when the
 * template is made; a declaration asks no permission, a create is a
 * caller's and takes `mount` over each volume and `relay` over
 * another daemon's record; and they are held for as long as the
 * template is on record, whether or not a tool is made from it. The
 * agent's own files and directories served live into the tool are
 * named only of an image that is lazy and of the `instance` scope: a
 * template that names one of an image of any other mode or scope is
 * refused where an agent comes to have it — the registration's
 * error, where it is declared, and the edit's, where it is listed.
 * The same template under the same owner is the same tool, whichever
 * way an agent has it.
 */
export const Template = z.object({
  image: Image,
  extra_memory: z.number().int().nonnegative(),
  extra_disk: z.number().int().nonnegative(),
  arguments: z.json(),
  /** The one provider the tool runs on, with the volumes of it the tool mounts. Named only with at least one volume mount. Absent, the caller chooses a provider at each start. */
  provider: Provider.optional(),
  /** Files of providers' volumes served live over FUSE into the tool container. */
  fuse_file_mounts: skipEmpty(z.array(FuseMount)),
  /** Directories of providers' volumes served live over FUSE into the tool container. */
  fuse_directory_mounts: skipEmpty(z.array(FuseMount)),
  /** Files of the agent container served live into the tool container. Only of an image that is lazy and of the `instance` scope. */
  agent_fuse_file_mounts: skipEmpty(z.array(Mount)),
  /** Directories of the agent container served live into the tool container. Only of an image that is lazy and of the `instance` scope. */
  agent_fuse_directory_mounts: skipEmpty(z.array(Mount)),
  /** What of the tool is reached at a public URL: see `daemon.expose`. Of an image of any mode and scope. Open for as long as the tool is there to expose. Absent when empty. */
  expose: skipEmpty(z.array(Expose)),
});
export type Template = z.infer<typeof Template>;

/**
 * The template as its id hashes it: the same, with the image's
 * references absent, and every member the daemon leaves out when
 * empty left out — the provider's `volume_mounts`, each list of
 * mounts and of exposures, a FUSE mount's `route` — so that an empty list and an
 * absent one are one template.
 */
export function hashed(template: Template): Template {
  const { provider, fuse_file_mounts, fuse_directory_mounts, agent_fuse_file_mounts, agent_fuse_directory_mounts, expose, ...rest } = template;
  const named = {
    provider: hashedProvider(provider),
    fuse_file_mounts: hashedMounts(fuse_file_mounts),
    fuse_directory_mounts: hashedMounts(fuse_directory_mounts),
    agent_fuse_file_mounts: agent_fuse_file_mounts === undefined || agent_fuse_file_mounts.length === 0 ? undefined : agent_fuse_file_mounts,
    agent_fuse_directory_mounts:
      agent_fuse_directory_mounts === undefined || agent_fuse_directory_mounts.length === 0 ? undefined : agent_fuse_directory_mounts,
    expose: expose === undefined || expose.length === 0 ? undefined : expose,
  };
  const present = Object.fromEntries(Object.entries(named).filter(([, value]) => value !== undefined));
  return { ...rest, ...present, image: hashedImage(template.image) } as Template;
}

/** The template's id: the lowercase hexadecimal SHA-256 of its canonical bytes. */
export function id(template: Template): Promise<string> {
  return sha256(hashed(template));
}
