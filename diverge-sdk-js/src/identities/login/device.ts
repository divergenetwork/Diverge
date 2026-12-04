// Asking for a device code.

import { z } from "zod";
import * as file_lock from "../../file_lock/index.js";
import { now } from "../claims.js";
import { at, discover } from "../discovery.js";
import { IdentityError } from "../error.js";
import { type Identities, folderOwned } from "../identities.js";
import { ensureKey } from "../key.js";
import type { Name } from "../name.js";
import { post } from "../oauth.js";
import { ALG } from "../proof.js";
import { Pending } from "./pending.js";

/** The interval RFC 8628 §3.2 has a client poll at when the issuer names none. */
const INTERVAL = 5;

/** `scope` with `openid` and `offline_access` added where it lacks them. */
export function scoped(scope: string): string {
  const values = scope.split(/[\t\n\f\r ]+/).filter((value) => value !== "");
  for (const needed of ["openid", "offline_access"]) {
    if (!values.includes(needed)) {
      values.push(needed);
    }
  }
  return values.join(" ");
}

/** The device authorization endpoint's answer, RFC 8628 §3.2. */
const DeviceCode = z.object({
  device_code: z.string(),
  user_code: z.string(),
  verification_uri: z.string(),
  verification_uri_complete: z.string().nullish(),
  expires_in: z.number().int().nonnegative(),
  interval: z.number().int().nonnegative().nullish(),
});

/**
 * Begin signing `name` in as the public client `clientId`, asking for
 * `scope` — `openid` and `offline_access` added where it lacks them —
 * and, where given, for an access token for `resource`. The identity's
 * lock is taken first, waiting while another holds it, and held by the
 * `Pending` until the login ends; a failure here lets it go at once.
 */
export async function login(identities: Identities, name: Name, clientId: string, scope: string, resource: string | null): Promise<Pending> {
  const paths = identities.paths(name);
  await folderOwned(paths.folder);
  let held: file_lock.Held;
  try {
    held = await file_lock.waitExclusive(paths.lock);
  } catch (error) {
    throw new IdentityError({ kind: "lock" }, error);
  }
  return begin(identities, held, name, clientId, scope, resource);
}

/** `login`, the lock taken only if nobody holds it: `held` at once if another does, and nothing asked of the issuer. */
export async function tryLogin(identities: Identities, name: Name, clientId: string, scope: string, resource: string | null): Promise<Pending> {
  const paths = identities.paths(name);
  await folderOwned(paths.folder);
  let held: file_lock.Held | null;
  try {
    held = await file_lock.tryExclusive(paths.lock);
  } catch (error) {
    throw new IdentityError({ kind: "lock" }, error);
  }
  if (held === null) {
    throw new IdentityError({ kind: "held", name });
  }
  return begin(identities, held, name, clientId, scope, resource);
}

/**
 * The login, the identity's lock in hand: the identity's key read, and
 * made where it has none; the discovery document read, which must name
 * `ML-DSA-87` among the algorithms the issuer takes a proof signed with;
 * the device code asked for; and the `Pending` holding the lock from
 * here on — a failure here lets it go at once.
 */
async function begin(identities: Identities, held: file_lock.Held, name: Name, clientId: string, scope: string, resource: string | null): Promise<Pending> {
  try {
    const issuer = name.issuer;
    const { key } = await ensureKey(identities.paths(name));
    const discovery = await discover(issuer);
    if (!(discovery.dpop_signing_alg_values_supported ?? []).includes(ALG)) {
      throw new IdentityError({
        kind: "discovery",
        why: `the document at \`${at(issuer)}\` names no \`${ALG}\` among its \`dpop_signing_alg_values_supported\`: the issuer binds no token to a key as RFC 9449 does`,
      });
    }
    const device = discovery.device_authorization_endpoint;
    if (device === null || device === undefined) {
      throw new IdentityError({ kind: "discovery", why: `the document at \`${at(issuer)}\` names no device authorization endpoint` });
    }
    const asked = scoped(scope);
    const form: Array<readonly [string, string]> = [
      ["client_id", clientId],
      ["scope", asked],
    ];
    if (resource !== null) {
      form.push(["resource", resource]);
    }
    const answer = await post(device, form, null, DeviceCode);
    if ("refused" in answer) {
      throw new IdentityError({ kind: "refused", code: answer.refused.error, description: answer.refused.error_description ?? null });
    }
    const code = answer.answered;
    return new Pending({
      user_code: code.user_code,
      verification_uri: code.verification_uri,
      verification_uri_complete: code.verification_uri_complete ?? null,
      expires_in: code.expires_in,
      identities,
      name,
      held,
      issuer: discovery.issuer,
      clientId,
      tokenEndpoint: discovery.token_endpoint,
      scope: asked,
      resource,
      key,
      deviceCode: code.device_code,
      interval: code.interval ?? INTERVAL,
      expires: now() + code.expires_in,
    });
  } catch (error) {
    await held.release();
    throw error;
  }
}
