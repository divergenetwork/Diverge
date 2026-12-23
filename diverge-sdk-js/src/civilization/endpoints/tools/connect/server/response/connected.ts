// What the civilization tells of a tool it connected.

import { z } from "zod";
import { Image } from "../../../../../../civilization/endpoints/agents/create/client/request/image.js";

/**
 * What the connecting civilization cannot see of the tool, since the
 * civilization that answers ran its container and the connecting civilization
 * did not: the image the container was made from, the template the
 * tool was made from, and the name the tool's MCP server gives
 * itself. The connecting civilization attests the first two on everything
 * the tool answers its agents, as its own stamp of the tool — see
 * `shared.mcp.attestation` — in place of whatever the answering
 * civilization stamped, and merges the tool's list into its agents' under
 * the third, folded: see `shared.mcp.prefix.fold`. The tool's mode is
 * not told: a connecting civilization holds a lazy tool and an eager one
 * the same way, and does not need to know which it holds.
 */
export const Connected = z.object({
  /** The image the tool's container was made from. */
  image: Image,
  /** The template the tool was made from, by id. */
  template: z.string(),
  /** The name the tool's MCP server gives itself: its `serverInfo.name`, as the tool's run told it. */
  name: z.string(),
});
export type Connected = z.infer<typeof Connected>;
