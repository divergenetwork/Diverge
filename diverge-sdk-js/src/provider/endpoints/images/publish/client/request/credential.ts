// What a publish writes to the registry as.

import { z } from "zod";
import type { Reader, Writer } from "../../../../postcard.js";

/**
 * The credential a publish presents to the registry: a username and a
 * password.
 *
 * 1. **Two values, as a registry takes them.** The password is
 *    whatever the registry accepts beside the username — a password,
 *    an access token, a robot's secret.
 * 2. **For this publish alone.** The provider presents it to the
 *    registry named and to that registry's token service, for the
 *    length of the publish, and keeps nothing of it after.
 * 3. **Never shown.** `show` prints the username and no password.
 */
export const Credential = z.object({
  /** The username. */
  username: z.string(),
  /** The password, or the token the registry takes in its place. */
  password: z.string(),
});
export type Credential = z.infer<typeof Credential>;

/** The username, and that there is a password: rule 3, as the Rust's `Debug`. */
export function show(credential: Credential): string {
  return `Credential { username: ${JSON.stringify(credential.username)}, password: "…" }`;
}

/** As postcard. */
export function writeCredential(writer: Writer, credential: Credential): void {
  writer.string(credential.username).string(credential.password);
}

/** Read from postcard. */
export function readCredential(reader: Reader): Credential {
  return { username: reader.string(), password: reader.string() };
}
