// A request, as a listener is sent it.

import { z } from "zod";
import { ContentBlockSchema } from "../../../../../../shared/mcp/rmcp.js";
import { RequestId } from "../../../id.js";
import { Creator } from "../../../../../creator/creator.js";

/** One request made of the listener. */
export const Asked = z.object({
  /** What the request is known by: what an answer to it, and its withdrawal, name. */
  id: RequestId,
  /** The request: content blocks, as its creator wrote them. The daemon reads none of it. */
  request: z.array(ContentBlockSchema),
  /** Whether the request takes an answer, as its creator said at its create. `false`: an answer the listener gives is not delivered, and the request stands until it is withdrawn. The daemon always says it. It is read as absent here, and not refused, from a daemon made before requests said it: every request of such a daemon takes an answer, so absent is read as `true`. */
  respondable: z.boolean().optional(),
  /** Who made the request: an account, by its identity, or an agent or a tool, as the daemon names a party. Whom an answer goes to. */
  from: Creator,
});
export type Asked = z.infer<typeof Asked>;
