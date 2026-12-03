// An error the daemon met keeping a tool, as the tool's log keeps it.

import { z } from "zod";
import * as shared from "../../shared/error.js";

/**
 * An error of the daemon's own, met keeping the tool — kept under its
 * own member so nothing in it is mistaken for the item's `type`.
 */
export const Error = z.object({
  /** The error, whole. */
  error: shared.Error,
});
export type Error = z.infer<typeof Error>;
