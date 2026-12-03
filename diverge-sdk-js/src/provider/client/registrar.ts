// What a container declares at registration, served by the caller.

import type { Error } from "../../shared/error.js";
import type { Grant } from "../../shared/permission/grant.js";
import type { Template } from "../../shared/containers/dependencies/template.js";

/**
 * The caller's answer to a provider asking it to register a
 * container: deploy the dependencies its program declared, and hold
 * it to the permissions it declared.
 *
 * Each dependency is a tool container the caller runs and serves to
 * the container under the template's id among the MCP servers it
 * answers the container's tool calls with. Each permission is a grant
 * the container's program holds over the caller for the run, and the
 * whole of what it may ask. The provider asks once per run, before
 * the id, and only when the container declared at least one of
 * either; the run goes on to its id when this resolves `undefined`,
 * and ends, the container stopped, on `{ error }`, the error carried
 * to the caller as the caller's policy.
 */
export interface Registrar {
  /**
   * Run every dependency for the container running under `id` — the
   * id its run will answer, told first so the caller can serve the
   * container's paths into the dependencies — and hold the container
   * to `permissions`; or say why not.
   */
  register(id: string, dependencies: readonly Template[], permissions: readonly Grant[]): Promise<{ readonly error: Error } | undefined>;
}
