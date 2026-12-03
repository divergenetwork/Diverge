// Which kinds of item a logs read is narrowed to.

import { z } from "zod";
import { ItemType } from "./item_type.js";

/**
 * The kinds of item a logs read sends: those listed, or every one but
 * those listed. In a request these are the request's own members,
 * `include` and `exclude`, and not an object beneath one. One or the
 * other: a request holding both does not decode, and one holding
 * neither is narrowed by kind not at all. `include` sends an item
 * whose kind is any one of those listed, and an empty list sends
 * nothing; `exclude` sends an item whose kind is none of those listed,
 * and an empty list sends every item. A kind is its name, as the
 * item's own `type` carries it; one the log read does not have is
 * listed to no effect.
 */
export const Types = z.union([
  /** Only these kinds. */
  z.object({ include: z.array(ItemType), exclude: z.undefined().optional() }),
  /** Every kind but these. */
  z.object({ exclude: z.array(ItemType), include: z.undefined().optional() }),
]);
export type Types = z.infer<typeof Types>;

/** No narrowing by kind: neither member is there. */
export const Every = z.object({ include: z.undefined().optional(), exclude: z.undefined().optional() });
export type Every = z.infer<typeof Every>;
