// One kind of chunk: `assistant_reasoning`.

import { z } from "zod";
import { TextContentSchema } from "@modelcontextprotocol/core";
import { Logprob } from "./logprobs.js";
import * as rmcp from "../../../../../../../shared/mcp/rmcp.js";

/** `AssistantReasoningChunk`'s discriminator: its `type`, always `"assistant_reasoning"`. */
export const AssistantReasoningChunkType = z.literal("assistant_reasoning");
export type AssistantReasoningChunkType = z.infer<typeof AssistantReasoningChunkType>;

/**
 * The model's reasoning.
 *
 * A DELTA, like `AssistantTextContentChunk`: fragments arrive and a
 * caller concatenates them.
 *
 * The payload is MCP's `TextContent`, not a bare `String`. Same
 * vocabulary as ordinary content, so nothing here needs its own
 * handling — and `_meta` and `annotations` come along, which a `String`
 * has nowhere to put.
 *
 * Structurally identical to the text and refusal chunks, and that is
 * fine precisely because the `type` constants differ: the untagged enum
 * decides on the discriminator, never on shape, so payloads may
 * coincide without becoming ambiguous.
 */
export const AssistantReasoningChunk = z.object({
  /** Which kind this is. */
  type: AssistantReasoningChunkType,
  /** The tool call this is part of, when the loop ran it inside one; absent at the top. */
  parent_tool_call_id: z.string().optional(),
  /** What the model thought of each token, where the provider says. */
  logprobs: z.array(Logprob).optional(),
  /** The content, MCP's own, flattened in: its `type` is this chunk's. */
  ...rmcp.shaped(TextContentSchema.omit({ type: true }).shape, rmcp.TEXT),
});
export type AssistantReasoningChunk = z.infer<typeof AssistantReasoningChunk>;
