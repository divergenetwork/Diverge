// A delivered message as its parts.

import type { z } from "zod";
import type { ContentBlockSchema } from "@modelcontextprotocol/core";
import type { AgenticLoopChunk } from "./chunk.js";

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
    const { type, ...inner } = block;
    switch (type) {
      case "text":
        parts.push({ ...(inner as object), type: "user_text_content", key } as AgenticLoopChunk);
        break;
      case "image":
        parts.push({ ...(inner as object), type: "user_image_content", key } as AgenticLoopChunk);
        break;
      case "audio":
        parts.push({ ...(inner as object), type: "user_audio_content", key } as AgenticLoopChunk);
        break;
      case "resource":
        parts.push({ ...(inner as object), type: "user_resource", key } as AgenticLoopChunk);
        break;
      case "resource_link":
        parts.push({ ...(inner as object), type: "user_resource_link", key } as AgenticLoopChunk);
        break;
      default:
        break;
    }
  }
  return parts;
}
