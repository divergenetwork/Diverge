// A member an edit may leave, clear or replace.
//
// An edit names each member three ways: absent leaves the record's,
// `null` clears it, and a value replaces it. The Rust reads that as
// `Option<Option<T>>` and needs a deserializer to keep a present `null`
// apart from absence; a zod schema keeps them apart by itself.

import type { z } from "zod";

/**
 * A member an edit may leave, clear or replace: absent (`undefined`)
 * leaves it, `null` clears it, a value replaces it. `schema` is the
 * value's own.
 */
export function deserialize<T extends z.ZodType>(schema: T) {
  return schema.nullable().optional();
}
