// One identity, as a list answers it.

import { z } from "zod";

/** Where an identity is kept: in the civilization's database, or in a file on its host and not in its database. */
export const Source = z.enum(["postgres", "filesystem"]);
export type Source = z.infer<typeof Source>;

/** One identity the civilization is signed in as: its issuer, its subject, the tags the civilization keeps on it, and where it is kept. No token is ever answered. */
export const Identity = z.object({
  /** The issuer, exactly as its tokens' `iss` names it. */
  issuer: z.string(),
  /** The subject: its tokens' `sub`. */
  subject: z.string(),
  /** The tags on it, sorted; none where it has none. */
  tags: z.array(z.string()),
  /** Where it is kept. */
  source: Source,
});
export type Identity = z.infer<typeof Identity>;
