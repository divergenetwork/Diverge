// The answer to a resource listing.

import { json, tagged } from "../../../../../../../../wire/encode.js";
import * as rmcp from "../../../../../../../../shared/mcp/rmcp.js";
import type { Frame } from "../../../../../../../../shared/mcp/list_resources/response/frame.js";

/**
 * The answer to a resource listing. See `shared.mcp.list_resources.response.Frame`, the shared frame,
 * under this scope's path: the path says this scope's answer lives
 * here, and it does.
 */
export { Frame, decode } from "../../../../../../../../shared/mcp/list_resources/response/frame.js";

/** The frame as its payload: one byte — `0` for `result`, `1` for `error` — then that variant's JSON. */
export function encode(frame: Frame): Uint8Array {
  return "error" in frame ? tagged(1, json(rmcp.ErrorDataSchema, frame.error)) : tagged(0, json(rmcp.ListResourcesResultSchema, frame.result));
}
