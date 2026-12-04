// What opens a frontend request: its method, its path and its headers.

import { z } from "zod";

/**
 * One HTTP request's head: the method, the path with its query —
 * `/frontend` or beneath it; for an API request, which has the same
 * form, `/api` or beneath it — and the headers in their order, each a
 * name and a value; a name may repeat.
 */
const Members = z.object({
  /** The method, as HTTP writes it: `GET`, `POST`, …. */
  method: z.string(),
  /** The path and the query, as the request line carries them: `/frontend/items?page=2`. */
  path: z.string(),
  /** The headers, each `[name, value]`, in their order. Absent reads as empty; `encode` always writes it, `[]` where there are none, as the Rust does. */
  headers: z.array(z.tuple([z.string(), z.string()])).optional(),
});

/**
 * `value` with `headers` right after `path`, `[]` where there are
 * none: as the Rust's `#[serde(default)]` without a skip writes a
 * head's, flattened into another struct or not.
 */
export function headed<T extends { readonly path: string; readonly headers?: ReadonlyArray<readonly [string, string]> | undefined }>(value: T): T {
  const out: Record<string, unknown> = {};
  for (const [key, member] of Object.entries(value)) {
    if (key === "headers") {
      continue;
    }
    out[key] = member;
    if (key === "path") {
      out.headers = value.headers ?? [];
    }
  }
  return out as T;
}

/** Parsed, a head is written as the Rust writes it: `headed`. */
export const Head = Members.overwrite(headed);
export type Head = z.infer<typeof Head>;
