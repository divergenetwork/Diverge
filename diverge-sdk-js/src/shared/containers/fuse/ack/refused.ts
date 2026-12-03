// Why a mutation did not happen, owned.

import { z } from "zod";

/**
 * A mutation the caller did not make: the owned form of the two
 * refusing kinds of an ack, which a caller's server answers with and
 * the answering side turns into the frame. `read_only`: the volume
 * behind the mount is read only, so no change is made there and none
 * is faked. `error`: it did not happen, and this says why, for a
 * reader rather than a program.
 */
export const Refused = z.union([z.literal("read_only"), z.strictObject({ error: z.string() })]);
export type Refused = z.infer<typeof Refused>;
