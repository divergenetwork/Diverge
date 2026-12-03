// An API request's path: a frontend request's own rules, beneath `/api`.

import type { Head } from "../../frontend/request/head.js";
import { beneath } from "../../frontend/request/request.js";

/** The prefix every reachable path begins with. */
export const PREFIX = "/api";

/** Whether `head`'s path is one an API request may reach: one beneath `PREFIX`, by the rules a frontend request's path is held to beneath its own. */
export function reachable(head: Head): boolean {
  return beneath(head, PREFIX);
}

/** An API request as a run scope's channel carries it: a frontend request's own form. */
export { Request } from "../../frontend/request/request.js";
