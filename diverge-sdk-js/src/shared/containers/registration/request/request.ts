// What a container declared at registration, as the provider relays it.

import { z } from "zod";
import { jsonOf } from "../../../../wire/decode.js";
import { json, skipEmpty } from "../../../../wire/encode.js";
import { Grant } from "../../../permission/grant.js";
import { Template } from "../../dependencies/template.js";

/**
 * The dependencies and the permissions, as the container's proxy
 * answered `Begun` with them, and the run's id.
 */
export const Request = z.object({
  /**
   * The run's id: the one the `Id` response carries after the
   * registration, told here first so that the caller can serve the
   * container's own paths into the dependencies before the id is
   * answered.
   */
  id: z.string(),
  /** The dependencies, in the order the program declared them. Absent when empty, which a tool container's always is. */
  dependencies: skipEmpty(z.array(Template)),
  /** What the program may ask of the caller, as grants, in the order it declared them: the whole of its authority for the run. Absent when empty. */
  permissions: skipEmpty(z.array(Grant)),
});
export type Request = z.infer<typeof Request>;

/** Its JSON, and nothing in front of it. */
export function encode(request: Request): Uint8Array {
  return json(Request, request);
}

/** The request out of its JSON. */
export function decode(bytes: Uint8Array): Request {
  return Request.parse(jsonOf(bytes));
}
