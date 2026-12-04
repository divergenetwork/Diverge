// A delivered message as its parts.

import type { z } from "zod";
import type { ContentBlockSchema } from "@modelcontextprotocol/core";
import type { AgenticLoopChunk } from "./chunk.js";
import * as rmcp from "../../../../../../../shared/mcp/rmcp.js";

/**
 * One chunk per block of a delivered message, in the message's order,
 * each under the message's `key`: what every image yields at the
 * position a message landed, and first of all for the message a run
 * started on.
 *
 * A block of a kind this package does not know — MCP's content is
 * open-ended — yields nothing: the image refused the message before
 * it was taken, so none reaches here.
 */
export function user_parts(key: string, content: ReadonlyArray<z.infer<typeof ContentBlockSchema>>): AgenticLoopChunk[] {
  const parts: AgenticLoopChunk[] = [];
  for (const block of content) {
    // `type` and `key` first, then the block's own members in rmcp's
    // order, as the Rust's flatten writes them.
    const { type, ...inner } = rmcp.contentBlock(block) as typeof block;
    switch (type) {
      case "text":
        parts.push({ type: "user_text_content", key, ...(inner as object) } as AgenticLoopChunk);
        break;
      case "image":
        parts.push({ type: "user_image_content", key, ...(inner as object) } as AgenticLoopChunk);
        break;
      case "audio":
        parts.push({ type: "user_audio_content", key, ...(inner as object) } as AgenticLoopChunk);
        break;
      case "resource":
        parts.push({ type: "user_resource", key, ...(inner as object) } as AgenticLoopChunk);
        break;
      case "resource_link":
        parts.push({ type: "user_resource_link", key, ...(inner as object) } as AgenticLoopChunk);
        break;
      default:
        break;
    }
  }
  return parts;
}
