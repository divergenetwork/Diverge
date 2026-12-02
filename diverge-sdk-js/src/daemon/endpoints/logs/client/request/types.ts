// Which kinds of item a logs read is narrowed to.

import { z } from "zod";
import { ItemType } from "./item_type.js";

/**
 * The kinds of item a logs read sends: those listed, or every one but
 * those listed. One or the other, by shape — `{"include":[…]}` or
 * `{"exclude":[…]}` — and an object holding both, or neither, does
 * not decode. `include` sends an item whose kind is any one of those
 * listed, and an empty list sends nothing; `exclude` sends an item
 * whose kind is none of those listed, and an empty list sends every
 * item. A kind is its name, as the item's own `type` carries it; one
 * the log read does not have is listed to no effect. One kind alone
 * is `{"include":[that kind]}`.
 */
export const Types = z.union([
  /** Only these kinds. */
  z.strictObject({ include: z.array(ItemType) }),
  /** Every kind but these. */
  z.strictObject({ exclude: z.array(ItemType) }),
]);
export type Types = z.infer<typeof Types>;
