// What `POST /register` answers with: the dependencies the program
// wants beside it, each one a tool container the caller deploys.

import { z } from "zod";
import { Template } from "../../../../shared/containers/dependencies/template.js";
import { skipEmpty } from "../../../../wire/encode.js";

/**
 * The body of a `2xx` to `POST /register`.
 *
 * Fixed for the container's life, as the arguments are: registration
 * happens once, and this is what the program says it needs, once. An
 * empty answer — `{}` is one — is a program that needs nothing.
 * The proxy carries them to the provider on its `begun`, and the
 * provider asks the caller to deploy each dependency; see `Template`
 * for what a dependency is, and for what the image can say of one and
 * what it cannot.
 */
export const Response = z.object({
  /** The dependencies, in the order the program names them. A tool container's are ignored. Absent, none. */
  dependencies: skipEmpty(z.array(Template)),
});
export type Response = z.infer<typeof Response>;
