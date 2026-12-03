// An issuer's discovery document.

import { z } from "zod";
import { IdentityError } from "./error.js";

/** What a login and a verification need of the document, OpenID Connect Discovery §3 and RFC 8628 §4. */
export const Discovery = z.object({
  /** The issuer identifier, which must be the one asked for. */
  issuer: z.string(),
  /** The token endpoint. */
  token_endpoint: z.string(),
  /** The device authorization endpoint, where the issuer has one. */
  device_authorization_endpoint: z.string().nullish(),
  /** The key set's URL, where the issuer has one. */
  jwks_uri: z.string().nullish(),
  /** The algorithms the issuer takes a `DPoP` proof signed with, RFC 9449 §5.1; absent for an issuer that takes none. */
  dpop_signing_alg_values_supported: z.array(z.string()).optional(),
});
export type Discovery = z.infer<typeof Discovery>;

/** The hosts an `http` issuer may be at. */
const LOOPBACK = new Set(["127.0.0.1", "localhost", "[::1]"]);

/**
 * The discovery document of `issuer`, at
 * `<issuer>/.well-known/openid-configuration`. The rules:
 *
 * 1. `issuer` is an absolute URL whose scheme is `https`, or `http`
 *    with a loopback host — `127.0.0.1`, `localhost` or `[::1]` — else
 *    `issuer`.
 * 2. The document's `issuer` is `issuer`, exactly, else `discovery`.
 *
 * No redirect is followed.
 */
export async function discover(issuer: string): Promise<Discovery> {
  let url: URL;
  try {
    url = new URL(issuer);
  } catch {
    throw new IdentityError({ kind: "issuer", issuer });
  }
  if (!(url.protocol === "https:" || (url.protocol === "http:" && LOOPBACK.has(url.hostname)))) {
    throw new IdentityError({ kind: "issuer", issuer });
  }
  const body = await getJson(at(issuer));
  const parsed = Discovery.safeParse(body);
  if (!parsed.success) {
    throw new IdentityError({ kind: "http" }, parsed.error);
  }
  if (parsed.data.issuer !== issuer) {
    throw new IdentityError({ kind: "discovery", why: `the document at \`${at(issuer)}\` names the issuer \`${parsed.data.issuer}\`` });
  }
  return parsed.data;
}

/** The JSON at `url`, asked with no redirect followed; a failure, an error status, or a body that is no JSON, `http`. */
async function getJson(url: string): Promise<unknown> {
  try {
    const response = await fetch(url, { redirect: "manual" });
    if (response.status >= 400) {
      throw new Error(`HTTP status ${response.status} for \`${url}\``);
    }
    return (await response.json()) as unknown;
  } catch (error) {
    throw new IdentityError({ kind: "http" }, error);
  }
}

/** Where `issuer`'s discovery document is. */
export function at(issuer: string): string {
  return `${issuer.replace(/\/+$/, "")}/.well-known/openid-configuration`;
}
