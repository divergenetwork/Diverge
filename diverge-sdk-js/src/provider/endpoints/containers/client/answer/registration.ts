// The container's registration, served by the caller: its
// dependencies deployed, its permissions held.

import type { Handle } from "../../../../../wire/client/handle.js";
import type { Registrar } from "../../../../client/registrar.js";
import type { Template } from "../../../../../shared/containers/dependencies/template.js";
import * as response from "../../../../../shared/containers/registration/response/frame.js";
import type { Grant } from "../../../../../shared/permission/grant.js";
import { encoded } from "../encoders.js";
import { finish, respond } from "./send.js";

/** A thrown value's words. */
function message(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/** One frame, deployed or the caller's refusal, then the finish. A registrar that throws refuses with the thrown error's words. */
export async function registration(
  handle: Handle,
  scope: number,
  channel: number,
  id: string,
  dependencies: readonly Template[],
  permissions: readonly Grant[],
  registrar: Registrar,
): Promise<void> {
  let frame: response.Frame;
  try {
    const refused = await registrar.register(id, dependencies, permissions);
    frame = refused === undefined ? "deployed" : { error: refused.error };
  } catch (error) {
    frame = { error: message(error) };
  }
  await respond(handle, scope, channel, encoded(response.encode, frame));
  await finish(handle, scope, channel);
}
