// MCP's shapes as the Rust writes them: rmcp's members, in rmcp's order.
//
// Internal to this package: what `shared.mcp`'s encoders, and every
// frame that carries or flattens one of MCP's shapes, write such a
// value through. A value read by `@modelcontextprotocol/core`'s
// schemas, or built by a caller, holds its members in that order,
// which is not rmcp's: `_meta` before `annotations` on a content
// block, a resource's `uri` before its `name`, a tool result's
// `resultType` first. serde reads either alike; the bytes differ, and
// these make them the Rust's.
//
// Each writer below is one rmcp struct, its members by wire name in
// rmcp's declaration order (`model.rs`, `model/*.rs`, the version the
// Rust SDK pins, 3.11.0). A member rmcp does not have is DROPPED: the
// Rust reads the value into rmcp's struct, which has nowhere to keep
// it, so the Rust's bytes never carry it (a tool's `execution`, a
// call's `task`). An open map — `_meta`, `arguments`, a schema,
// `structuredContent` — is a `JsonObject` or a `Value` there, and is
// kept as it came.
//
// The schemas at the end are MCP's own under their own names, each
// writing on parse what rmcp writes: what this package's schemas hold
// where the Rust holds an rmcp type, so that parsing a value — which
// is how every encoder writes one — gives the Rust's bytes.

import { z } from "zod";
import * as core from "@modelcontextprotocol/core";

/** A writer: a value of one shape to the same value, its members in rmcp's order. */
export type Write = (value: unknown) => unknown;

/** The writers of a struct's members that are themselves MCP shapes, by wire name. */
export type Writers = Readonly<Record<string, Write>>;

/**
 * `value` with `order`'s members, those present, in that order, each
 * through its writer where it has one; a member `order` does not name
 * is dropped, as the Rust's struct drops it. Anything not a plain
 * object is returned as it is.
 */
export function ordered(value: unknown, order: readonly string[], writers: Writers = {}): unknown {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return value;
  }
  const object = value as Record<string, unknown>;
  const out: Record<string, unknown> = {};
  for (const key of order) {
    const member = object[key];
    if (member !== undefined) {
      const write = writers[key];
      out[key] = write === undefined ? member : write(member);
    }
  }
  return out;
}

/** Each item of an array through `write`. */
export function each(write: Write): Write {
  return (value) => (Array.isArray(value) ? value.map(write) : value);
}

/**
 * A zod shape's members in `order`, then the rest in theirs: how a
 * chunk that flattens one of MCP's shapes states the members in the
 * order the Rust's flatten writes them.
 */
export function shaped<S extends object>(shape: S, order: readonly string[]): S {
  const out: Record<string, unknown> = {};
  const all = shape as Record<string, unknown>;
  for (const key of order) {
    if (key in all) {
      out[key] = all[key];
    }
  }
  for (const key of Object.keys(all)) {
    if (!(key in out)) {
      out[key] = all[key];
    }
  }
  return out as S;
}

/** `Annotations`. */
export const ANNOTATIONS = ["audience", "priority", "lastModified"] as const;
/** `Icon`. */
export const ICON = ["src", "mimeType", "sizes", "theme"] as const;
/** `ResourceContents`, both variants: `text` and `blob` are each one's own. */
export const RESOURCE_CONTENTS = ["uri", "mimeType", "text", "blob", "_meta"] as const;
/** `Resource`: a resource listed, and a link's members behind its `type`. */
export const RESOURCE = ["uri", "name", "title", "description", "mimeType", "size", "icons", "_meta", "annotations"] as const;
/** `TextContent`, less the `type` its `ContentBlock` writes first. */
export const TEXT = ["text", "_meta", "annotations"] as const;
/** `ImageContent` and `AudioContent`, less the `type`. */
export const MEDIA = ["data", "mimeType", "_meta", "annotations"] as const;
/** `EmbeddedResource`, less the `type`. */
export const EMBEDDED_RESOURCE = ["resource", "_meta", "annotations"] as const;
/** `CallToolResult`. */
export const CALL_TOOL_RESULT = ["resultType", "content", "structuredContent", "isError", "_meta"] as const;
/** `Tool`. */
export const TOOL = ["name", "title", "description", "inputSchema", "outputSchema", "annotations", "icons", "_meta"] as const;
/** `ToolAnnotations`. */
export const TOOL_ANNOTATIONS = ["title", "readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"] as const;

/** An `Annotations`. */
export function annotations(value: unknown): unknown {
  return ordered(value, ANNOTATIONS);
}

/** An `Icon`. */
export function icon(value: unknown): unknown {
  return ordered(value, ICON);
}

/** A `ResourceContents`: text or blob. */
export function resourceContents(value: unknown): unknown {
  return ordered(value, RESOURCE_CONTENTS);
}

/** The writers of a `Resource`'s members. */
const RESOURCE_WRITERS: Writers = { icons: each(icon), annotations };

/** The writers of a content block's members. */
const CONTENT_WRITERS: Writers = { resource: resourceContents, annotations };

/** A `Resource`. */
export function resource(value: unknown): unknown {
  return ordered(value, RESOURCE, RESOURCE_WRITERS);
}

/**
 * The members of a content block flattened into something else, as
 * the Rust's `#[serde(flatten)]` of `TextContent`, `ImageContent`,
 * `AudioContent`, `EmbeddedResource` or `Resource` writes them: the
 * `leading` members (the type, then the flattening struct's own) in
 * that order, then the block's in rmcp's; `own` writes the
 * flattening struct's own members that need it.
 */
export function flattened(value: unknown, leading: readonly string[], inner: readonly string[], own: Writers = {}): unknown {
  return ordered(value, [...leading, ...inner], { ...RESOURCE_WRITERS, ...CONTENT_WRITERS, ...own });
}

/** A `ContentBlock`: `type` first, then the block's own members. */
export function contentBlock(value: unknown): unknown {
  if (typeof value !== "object" || value === null) {
    return value;
  }
  switch ((value as { type?: unknown }).type) {
    case "text":
      return flattened(value, ["type"], TEXT);
    case "image":
    case "audio":
      return flattened(value, ["type"], MEDIA);
    case "resource":
      return flattened(value, ["type"], EMBEDDED_RESOURCE);
    case "resource_link":
      return flattened(value, ["type"], RESOURCE);
    default:
      return value;
  }
}

/** The writers of a `CallToolResult`'s members. */
const CALL_TOOL_RESULT_WRITERS: Writers = { content: each(contentBlock) };

/**
 * A `CallToolResult`'s members behind `leading`: `content` always
 * written, `[]` where there is none, as rmcp's `#[serde(default)]`
 * without a skip writes it.
 */
export function flattenedCallToolResult(value: unknown, leading: readonly string[]): unknown {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return value;
  }
  const object = value as Record<string, unknown>;
  const whole = object.content === undefined ? { ...object, content: [] } : object;
  return ordered(whole, [...leading, ...CALL_TOOL_RESULT], CALL_TOOL_RESULT_WRITERS);
}

/** A `CallToolResult`. */
export function callToolResult(value: unknown): unknown {
  return flattenedCallToolResult(value, []);
}

/** A `ToolAnnotations`. */
export function toolAnnotations(value: unknown): unknown {
  return ordered(value, TOOL_ANNOTATIONS);
}

/** A `Tool`. */
export function tool(value: unknown): unknown {
  return ordered(value, TOOL, { annotations: toolAnnotations, icons: each(icon) });
}

/** A `ListToolsResult`. */
export function listToolsResult(value: unknown): unknown {
  return ordered(value, ["resultType", "_meta", "nextCursor", "ttlMs", "cacheScope", "tools"], { tools: each(tool) });
}

/** A `ListResourcesResult`. */
export function listResourcesResult(value: unknown): unknown {
  return ordered(value, ["resultType", "_meta", "nextCursor", "ttlMs", "cacheScope", "resources"], { resources: each(resource) });
}

/** A `ReadResourceResult`. */
export function readResourceResult(value: unknown): unknown {
  return ordered(value, ["resultType", "ttlMs", "cacheScope", "contents", "_meta"], { contents: each(resourceContents) });
}

/** An `ErrorData`. */
export function errorData(value: unknown): unknown {
  return ordered(value, ["code", "message", "data"]);
}

/** A `CallToolRequestParams`. */
export function callToolRequestParams(value: unknown): unknown {
  return ordered(value, ["_meta", "name", "arguments", "inputResponses", "requestState"]);
}

/** A `ReadResourceRequestParams`. */
export function readResourceRequestParams(value: unknown): unknown {
  return ordered(value, ["_meta", "uri", "inputResponses", "requestState"]);
}

/** A `PaginatedRequestParams`, or `null`. */
export function paginatedRequestParams(value: unknown): unknown {
  return ordered(value, ["_meta", "cursor"]);
}

/** Whether `value` is a JSON object: not `null`, not an array. */
function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/**
 * One of rmcp's typed notifications (`Notification<M, P>`): its params
 * struct's members after `_meta`, in declaration order, and those of
 * them it requires — a member that is `Option` there is optional here
 * and skipped when `None`.
 */
interface Typed {
  readonly members: readonly string[];
  readonly required: readonly string[];
  /** The writers of members that are rmcp structs themselves; `undefined` from one is a value rmcp cannot read. */
  readonly writers?: Writers;
}

/** A `SubscriptionFilter`'s members, every one an `Option` skipped when `None`. */
const SUBSCRIPTION_FILTER = ["toolsListChanged", "promptsListChanged", "resourcesListChanged", "resourceSubscriptions"] as const;

/** A `SubscriptionFilter`, or `undefined` where it is not an object. */
function subscriptionFilter(value: unknown): unknown {
  if (!isObject(value)) {
    return undefined;
  }
  const out: Record<string, unknown> = {};
  for (const key of SUBSCRIPTION_FILTER) {
    if (value[key] !== undefined && value[key] !== null) {
      out[key] = value[key];
    }
  }
  return out;
}

/**
 * The typed variants of rmcp's `ServerNotification`, by method, as
 * `model.rs` declares their params structs. `notifications/tasks`
 * (`TaskStatusNotificationParams`) is written by `taskParams`.
 */
const TYPED: Readonly<Record<string, Typed>> = {
  "notifications/cancelled": { members: ["requestId", "reason"], required: [] },
  "notifications/progress": { members: ["progressToken", "progress", "total", "message"], required: ["progressToken", "progress"] },
  "notifications/message": { members: ["level", "logger", "data"], required: ["level", "data"] },
  "notifications/resources/updated": { members: ["uri"], required: ["uri"] },
  "notifications/subscriptions/acknowledged": {
    members: ["notifications"],
    required: ["notifications"],
    writers: { notifications: subscriptionFilter },
  },
};

/** The variants of rmcp's `ServerNotification` that are `NotificationNoParam`. */
const NO_PARAM: ReadonlySet<string> = new Set([
  "notifications/resources/list_changed",
  "notifications/tools/list_changed",
  "notifications/prompts/list_changed",
]);

/** A `Task`'s members, as `model/task.rs` declares them; `ttlMs` is an `Option` serde writes `null`. */
const TASK = ["taskId", "status", "statusMessage", "createdAt", "lastUpdatedAt", "ttlMs", "pollIntervalMs"] as const;

/** The payload member a task's `status` requires, by status; a status not here has none. */
const TASK_PAYLOAD: Readonly<Record<string, string>> = {
  input_required: "inputRequests",
  completed: "result",
  failed: "error",
};

/** A `TaskStatus`, as rmcp reads one. */
const TASK_STATUSES: ReadonlySet<unknown> = new Set(["working", "input_required", "completed", "failed", "cancelled"]);

/**
 * A `TaskStatusNotificationParams`'s members after `_meta`, or
 * `undefined` where rmcp would not read them as one: the `Task`'s
 * members (`ttlMs` written `null` where it is absent), then the one
 * payload member its status requires, and no other.
 */
function taskParams(params: Record<string, unknown>): Record<string, unknown> | undefined {
  const { taskId, status, createdAt, lastUpdatedAt } = params;
  if (typeof taskId !== "string" || !TASK_STATUSES.has(status) || typeof createdAt !== "string" || typeof lastUpdatedAt !== "string") {
    return undefined;
  }
  const payload = TASK_PAYLOAD[status as string];
  if (payload !== undefined && !isObject(params[payload])) {
    return undefined;
  }
  const out: Record<string, unknown> = {};
  for (const key of TASK) {
    const value = params[key];
    if (key === "ttlMs") {
      out[key] = value ?? null;
    } else if (value !== undefined && value !== null) {
      out[key] = value;
    }
  }
  if (payload !== undefined) {
    out[payload] = params[payload];
  }
  return out;
}

/**
 * A typed notification's params members after `_meta`, or `undefined`
 * where rmcp would not read them as its struct: a required member
 * absent or `null` (`data`, a `Value`, may be `null`).
 */
function typedParams(typed: Typed, params: Record<string, unknown>): Record<string, unknown> | undefined {
  const out: Record<string, unknown> = {};
  for (const key of typed.members) {
    const write = typed.writers?.[key];
    const value = write === undefined || params[key] === undefined || params[key] === null ? params[key] : write(params[key]);
    if (value === undefined && params[key] !== undefined) {
      return undefined;
    }
    if (typed.required.includes(key)) {
      if (value === undefined || (value === null && key !== "data")) {
        return undefined;
      }
      out[key] = value;
    } else if (value !== undefined && value !== null) {
      out[key] = value;
    }
  }
  return out;
}

/**
 * A `ServerNotification`, written as rmcp 3.11.0's `serde_impl.rs`
 * writes it. rmcp reads the union untagged, each variant fixed to its
 * method, a `CustomNotification` last; what it writes is the variant's:
 *
 * 1. `_meta` is taken out of `params` on read and written back as the
 *    params' FIRST member, wherever it was; a `_meta` of `null` is
 *    none.
 * 2. A `NotificationNoParam` (the three `list_changed`) is
 *    `{"method"}` alone, or `{"method","params":{"_meta"}}` where
 *    there is a `_meta`: any other params member is dropped, and an
 *    empty `params` is not written.
 * 3. A typed `Notification<M, P>` ALWAYS writes `params`: absent or
 *    `null` reads as `{}`, so a notification with nothing in it is
 *    `"params":{}`. After `_meta`, the params struct's members in its
 *    order, an optional one skipped when absent or `null`, any other
 *    dropped.
 * 4. A typed one rmcp cannot read as its struct (a required member
 *    missing) is read as the custom notification instead, rule 5.
 * 5. A `CustomNotification` (any other method, MCP's
 *    `notifications/elicitation/complete` among them) ALWAYS writes
 *    `params`: `null` where there are none, else `_meta` first and
 *    the rest as they came.
 */
export function notification(value: unknown): unknown {
  if (!isObject(value) || typeof value.method !== "string") {
    return value;
  }
  const method = value.method;
  const params = isObject(value.params) ? value.params : undefined;
  const meta = params?._meta ?? undefined;
  const withMeta = (rest: Record<string, unknown>) => (meta === undefined ? rest : { _meta: meta, ...rest });
  if (NO_PARAM.has(method)) {
    return meta === undefined ? { method } : { method, params: { _meta: meta } };
  }
  const typed = TYPED[method];
  const rest =
    typed !== undefined
      ? typedParams(typed, params ?? {})
      : method === "notifications/tasks"
        ? taskParams(params ?? {})
        : undefined;
  if (rest !== undefined) {
    return { method, params: withMeta(rest) };
  }
  if (params === undefined) {
    return { method, params: null };
  }
  const { _meta: _, ...came } = params;
  return { method, params: withMeta(came) };
}

/**
 * `schema`, writing on parse what `write` writes: the same type, the
 * value in rmcp's members and order.
 */
function writing<S extends z.ZodType>(schema: S, write: Write): S {
  return schema.overwrite((value) => write(value) as typeof value);
}

/** MCP's `ContentBlock`, written as rmcp's. */
export const ContentBlockSchema: typeof core.ContentBlockSchema = writing(core.ContentBlockSchema, contentBlock);
/** MCP's `CallToolResult`, written as rmcp's. */
export const CallToolResultSchema: typeof core.CallToolResultSchema = writing(core.CallToolResultSchema, callToolResult);
/** MCP's `ListToolsResult`, written as rmcp's. */
export const ListToolsResultSchema: typeof core.ListToolsResultSchema = writing(core.ListToolsResultSchema, listToolsResult);
/** MCP's `ListResourcesResult`, written as rmcp's. */
export const ListResourcesResultSchema: typeof core.ListResourcesResultSchema = writing(core.ListResourcesResultSchema, listResourcesResult);
/** MCP's `ReadResourceResult`, written as rmcp's. */
export const ReadResourceResultSchema: typeof core.ReadResourceResultSchema = writing(core.ReadResourceResultSchema, readResourceResult);
/** MCP's `CallToolRequestParams`, written as rmcp's. */
export const CallToolRequestParamsSchema: typeof core.CallToolRequestParamsSchema = writing(core.CallToolRequestParamsSchema, callToolRequestParams);
/** MCP's `ReadResourceRequestParams`, written as rmcp's. */
export const ReadResourceRequestParamsSchema: typeof core.ReadResourceRequestParamsSchema = writing(core.ReadResourceRequestParamsSchema, readResourceRequestParams);
/** MCP's `PaginatedRequestParams`, written as rmcp's. */
export const PaginatedRequestParamsSchema: typeof core.PaginatedRequestParamsSchema = writing(core.PaginatedRequestParamsSchema, paginatedRequestParams);
/** MCP's error object (`ErrorData`), written as rmcp's. */
export const ErrorDataSchema: typeof core.JSONRPCErrorResponseSchema.shape.error = writing(core.JSONRPCErrorResponseSchema.shape.error, errorData);
/** MCP's server notifications or any notification, the union `shared.mcp` reads. */
const ANY_NOTIFICATION = core.ServerNotificationSchema.or(core.NotificationSchema);

/**
 * A notification as rmcp writes one: one of MCP's, or a custom
 * notification with no params, which rmcp writes `"params":null`
 * (`notification`, rule 5).
 */
export type Notification = z.output<typeof ANY_NOTIFICATION> | { method: string; params: null };

/**
 * A notification as `shared.mcp` reads one — `"params":null` read as
 * none, as rmcp reads it, where MCP's own schemas refuse it — written
 * as rmcp's.
 */
export const NotificationSchema: z.ZodType<Notification> = z
  .preprocess((value) => {
    if (!isObject(value) || value.params !== null) {
      return value;
    }
    const { params: _, ...rest } = value;
    return rest;
  }, ANY_NOTIFICATION)
  .overwrite((value) => notification(value) as typeof value);
