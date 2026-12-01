// The tool as a patch sees it.

import { z } from "zod";
import { Identity } from "../../../../../../daemon/agent_log/identity.js";
import { Expose } from "../../../../../../daemon/expose/expose.js";
import { FuseMount } from "../../../../../../daemon/endpoints/agents/create/client/request/fuse_mount.js";
import { VolumeMount } from "../../../../../../daemon/endpoints/agents/create/client/request/volume_mount.js";

/**
 * The members of a tool an edit may change, as one JSON document —
 * and what its result must be again: every member present, a
 * member the patch takes away read as absent or empty, and no
 * member this type does not have. Every member is the tool's own,
 * what its create named beside its template: the template's provider
 * and the template's mounts are not in this document, and no patch
 * reaches them. Not here: the template, the index, the creator, the
 * created time.
 */
export const Editable = z.strictObject({
  /** The name, or `null` for none. */
  name: z.string().nullable(),
  /** The tool's own provider, where its template names none, or `null` for none. A result that names one, the template naming one, is the edit's error. */
  provider: Identity.nullable(),
  /** Volumes of the provider in effect mounted into the container after the template's own, in order. With no provider in effect, an entry is the edit's error. */
  volume_mounts: z.array(VolumeMount),
  /** Files of providers' volumes served live over FUSE, after the template's own. */
  fuse_file_mounts: z.array(FuseMount),
  /** Directories of providers' volumes served live over FUSE, after the template's own. */
  fuse_directory_mounts: z.array(FuseMount),
  /** What of the tool is reached at a public URL beside what its template exposes. A result that differs is taken whether the tool's container is running or not. */
  expose: z.array(Expose),
});
export type Editable = z.infer<typeof Editable>;
