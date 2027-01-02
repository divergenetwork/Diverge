// What opens a frontend request: its method, its path and its headers.

import { z } from "zod";
import { valueOf } from "../../../../wire/decode.js";
import { json } from "../../../../wire/encode.js";
import { Head, headed } from "./head.js";

/** The prefix every reachable path begins with. */
export const PREFIX = "/frontend";

/**
 * A frontend request as a run scope's channel carries it: the head,
 * flat, and the write id the provider asks for the body by, as a
 * write's content is asked for.
 */
export const Request = z.object({
  /** The id the body is asked for by. */
  write_id: z.number().int().min(0).max(0xffffffff),
  ...Head.shape,
}).overwrite(headed);
export type Request = z.infer<typeof Request>;

/**
 * Whether `head`'s path is one beneath `prefix`, which is what a
 * request through one of a program's doors may reach: `/frontend` for
 * a frontend request, `/api` for an API request. The rules:
 *
 * 1. It is `prefix` itself, or begins with `prefix` followed by `/` or
 *    `?`.
 * 2. Before the query it climbs nowhere, however it is spelled: no
 *    segment of it is `.` or `..`, where `%2e` is read as `.`, and
 *    `%2f` and `%5c` as the end of a segment, in either case.
 * 3. Before the query it holds no backslash, and nowhere a `#` or a
 *    control character.
 * 4. Anything else is the program's to read, and reaches it as it is
 *    written: a `%2f`, `%5c` or `%2e` that climbs nowhere among the
 *    rest, and the whole of the query.
 */
export function beneath(head: Head, prefix: string): boolean {
  const path = head.path;
  // Rule 1.
  if (!path.startsWith(prefix)) {
    return false;
  }
  const after = path.slice(prefix.length);
  if (!(after === "" || after.startsWith("/") || after.startsWith("?"))) {
    return false;
  }
  // Rule 3.
  const before = path.split("?")[0] ?? path;
  if (before.includes("\\") || /[#\x00-\x1f\x7f]/.test(path)) {
    return false;
  }
  // Rule 2.
  const read = before.replace(/%2[eE]/g, ".").replace(/%2[fF]|%5[cC]/g, "/");
  return !read.split("/").some((segment) => segment === "." || segment === "..");
}

/** Whether the path is one a frontend request may reach: one `beneath` `PREFIX`. */
export function reachable(head: Head): boolean {
  return beneath(head, PREFIX);
}

/**
 * A head's JSON, `headers` always written — `"headers":[]` where there
 * are none — as the Rust's `#[serde(default)]` without a skip writes it.
 * Absent reads as empty, as there.
 */
export function encode(head: Head): Uint8Array {
  return json(Head, head);
}

/** A head out of its JSON. */
export function decode(bytes: Uint8Array): Head {
  return Head.parse(valueOf(bytes));
}
