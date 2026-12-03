// What comes in on the supervisor's stdin.

import { z } from "zod";

/**
 * One line of the supervisor's stdin: an object with a `type`, and
 * `shutdown` is the one type there is — stop the postmaster cleanly, a
 * fast stop, waited for, and exit with success. `{"type":"shutdown"}`.
 */
export const Command = z.discriminatedUnion("type", [z.object({ type: z.literal("shutdown") })]);
export type Command = z.infer<typeof Command>;
