// A token endpoint's answer.

import { z } from "zod";

/** A token endpoint's answer, RFC 6749 §5.1. */
export const Answered = z.object({
  /** The access token. */
  access_token: z.string().nullish(),
  /** The seconds it is good for, where it expires. */
  expires_in: z.number().int().nonnegative().nullish(),
  /** A refresh token. */
  refresh_token: z.string().nullish(),
  /** The ID token. */
  id_token: z.string().nullish(),
});
export type Answered = z.infer<typeof Answered>;
