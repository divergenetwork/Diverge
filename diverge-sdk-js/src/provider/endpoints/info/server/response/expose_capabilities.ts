// That a provider exposes: it serves a frontend or an API to the
// public.

import { z } from "zod";

/**
 * The provider exposes: `expose::url` answers the connected identity's
 * base URL, and `expose::run` serves, beneath it, a container's
 * frontend or API, or the requests the connector answers itself. An
 * object with no members: there is nothing to state but that it is
 * done, and a provider that exposes nothing states no object at all.
 */
export const ExposeCapabilities = z.strictObject({});
export type ExposeCapabilities = z.infer<typeof ExposeCapabilities>;
