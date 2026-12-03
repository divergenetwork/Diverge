// The accounts at a root, and everything asked as one.

import { mkdir, readdir, stat } from "node:fs/promises";
import { join } from "node:path";
import * as file_lock from "../file_lock/index.js";
import { type Account, usable } from "./account.js";
import { AccountError } from "./error.js";
import { info } from "./info.js";
import { type Which, issuer } from "./issuer.js";
import { begin, now } from "./login.js";
import { Pending } from "./pending.js";
import { type Paths, paths, readRecord, writeRecord } from "./record.js";
import { RefreshTokens, type RefreshToken, type Subject, Subjects, approve, readAnswer, request, setUsername, username, usernameTaken } from "./service.js";
import { good, renew } from "./tokens.js";

/** The folder under the root the accounts are kept in. */
export const FOLDER = "identity.diverge.network";

/** The issuer identifier of `identity.diverge.network`: the `iss` of every token it signs, exactly. */
export const ISSUER = "https://identity.diverge.network";

/** Where `identity.diverge.network` is: at its issuer identifier. */
export const SERVICE = ISSUER;

/** Diverge's own registry, as an image reference names it: the host, with no scheme. */
export const REGISTRY = "registry.diverge.network";

/** The one client `identity.diverge.network` has: what a login there signs in as. */
export const CLIENT_ID = "diverge";

/** The environment variable that says where `identity.diverge.network` is asked instead. */
export const SERVICE_VARIABLE = "DIVERGE_IDENTITY_URL";

/**
 * The accounts at a root, open: the folder, and where
 * `identity.diverge.network` is. Every request follows no redirect,
 * and names itself `diverge`.
 */
export class Accounts {
  /** `<root>/identity.diverge.network`. */
  readonly folder: string;
  /** Where `identity.diverge.network` is asked, less any trailing slash. */
  readonly service: string;

  private constructor(folder: string, service: string) {
    this.folder = folder;
    this.service = service;
  }

  /**
   * The accounts under `<root>/identity.diverge.network/`, the folder
   * made owner-only where it is absent; `identity.diverge.network` asked
   * at `SERVICE`, or at what `SERVICE_VARIABLE` holds where it is set
   * and not empty, less any trailing slash.
   */
  static async open(root: string): Promise<Accounts> {
    const folder = join(root, FOLDER);
    try {
      await mkdir(folder, { recursive: true, mode: 0o700 });
    } catch (error) {
      throw new AccountError({ kind: "io", path: folder }, error);
    }
    const variable = process.env[SERVICE_VARIABLE];
    const service = variable !== undefined && variable !== "" ? variable : SERVICE;
    return new Accounts(folder, service.replace(/\/+$/, ""));
  }

  /** The files of `account`. */
  paths(account: Account): Paths {
    return paths(this.folder, account);
  }

  /** Whether `account` is one of the host's: whether it has a file. The file is not read, and no lock is taken. */
  async holds(account: Account): Promise<boolean> {
    if (account.issuer === "" || account.issuer.includes(".") || !usable(account.id)) {
      return false;
    }
    const record = this.paths(account).record;
    try {
      await stat(record);
      return true;
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        return false;
      }
      throw new AccountError({ kind: "io", path: record }, error);
    }
  }

  /** Every account, by issuer and then id, as the files are named. No file is read, and no lock is taken. */
  async list(): Promise<Account[]> {
    let names: string[];
    try {
      names = await readdir(this.folder);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        return [];
      }
      throw new AccountError({ kind: "io", path: this.folder }, error);
    }
    const accounts: Account[] = [];
    for (const name of names) {
      if (!name.endsWith(".json")) {
        continue;
      }
      const stem = name.slice(0, -".json".length);
      if (stem.startsWith(".")) {
        continue;
      }
      const dot = stem.indexOf(".");
      if (dot < 0) {
        continue;
      }
      const account = { issuer: stem.slice(0, dot), id: stem.slice(dot + 1) };
      if (account.issuer !== "" && usable(account.id)) {
        accounts.push(account);
      }
    }
    return accounts.sort((a, b) => compare(a.issuer, b.issuer) || compare(a.id, b.id));
  }

  /**
   * `account`'s token, `which` of the two, good to use now: the one way
   * a token is had. In order:
   *
   * 1. **The account is there**, found before any lock is taken.
   * 2. **The lock is taken**, waited for while another holds it.
   * 3. **The file is read**, under the lock.
   * 4. **A token still good is answered** as it is, and the lock let go.
   * 5. **Any other is renewed**, the file written, and the lock let go.
   * 6. **Signed out.** No such token, nothing to renew it by, a renewal
   *    refused, and one that answers a token no better, are
   *    `signed_out`. The file is kept.
   */
  async token(account: Account, which: Which): Promise<string> {
    // Rule 1.
    const from = issuer(account.issuer);
    if (!usable(account.id)) {
      throw new AccountError({ kind: "missing", account });
    }
    const files = this.paths(account);
    try {
      await stat(files.record);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        throw new AccountError({ kind: "missing", account });
      }
      throw new AccountError({ kind: "io", path: files.record }, error);
    }
    // Rule 2.
    let held: file_lock.Held;
    try {
      held = await file_lock.waitExclusive(files.lock);
    } catch (error) {
      throw new AccountError({ kind: "lock" }, error);
    }
    let renewed: string | null;
    try {
      // Rule 3.
      const record = await readRecord(files);
      if (record === null) {
        throw new AccountError({ kind: "missing", account });
      }
      // Rule 4.
      const token = good(record, which, now());
      if (token !== null) {
        return token;
      }
      // Rule 5.
      try {
        await renew(record, from, now());
      } catch (error) {
        throw error instanceof AccountError && error.detail.kind === "refused" ? new AccountError({ kind: "signed_out", account }) : error;
      }
      await writeRecord(files, record);
      renewed = good(record, which, now());
    } finally {
      await held.release();
    }
    // Rule 6.
    if (renewed === null) {
      throw new AccountError({ kind: "signed_out", account });
    }
    return renewed;
  }

  /** What `account`'s issuer says of its user — see `info` — its access token had as every token is; a refusal is `signed_out`. */
  async info(account: Account): Promise<unknown> {
    const from = issuer(account.issuer);
    const token = await this.token(account, "access");
    try {
      return await info(from, token);
    } catch (error) {
      throw error instanceof AccountError && error.detail.kind === "refused" ? new AccountError({ kind: "signed_out", account }) : error;
    }
  }

  /** Begin signing in at the issuer named `name`, for an account kept in a file here. No lock is taken yet: whose account it is, is not known until the login ends. */
  async login(name: string): Promise<Pending> {
    return new Pending(this, await begin(issuer(name)));
  }

  /** `approve`, as `account`. */
  async approve(account: Account, userCode: string, name: string): Promise<string> {
    const from = issuer(account.issuer);
    return approve(this.service, from, await this.token(account, from.presents), userCode, name);
  }

  /** `username`, as `account`. */
  async username(account: Account): Promise<string | null> {
    const from = issuer(account.issuer);
    return username(this.service, from, await this.token(account, from.presents));
  }

  /** `setUsername`, as `account`. */
  async setUsername(account: Account, name: string): Promise<string> {
    const from = issuer(account.issuer);
    return setUsername(this.service, from, await this.token(account, from.presents), name);
  }

  /** `usernameTaken`, asked as nobody. */
  usernameTaken(name: string): Promise<boolean> {
    return usernameTaken(this.service, name);
  }

  /** The account on this host whose username is `name`, or `null`. Every account is asked at once; a signed-out one is none's. */
  async owner(name: string): Promise<Account | null> {
    const held = await this.list();
    const asked = await Promise.all(
      held.map((account) =>
        this.username(account).then(
          (its) => ({ ok: true as const, its }),
          (error: unknown) => ({ ok: false as const, error }),
        ),
      ),
    );
    for (const [at, answer] of asked.entries()) {
      if (answer.ok) {
        if (answer.its === name) {
          return held[at] as Account;
        }
      } else if (!(answer.error instanceof AccountError && answer.error.detail.kind === "signed_out")) {
        throw answer.error;
      }
    }
    return null;
  }

  /** Every subject of `account`'s that is signed in somewhere: `GET /subjects`. */
  async subjects(account: Account): Promise<Subject[]> {
    return readAnswer(Subjects, await this.#send(account, "GET", ["subjects"])).subjects;
  }

  /** Every refresh token of `account`'s subject named `name`, the oldest first: `GET /subjects/{name}/refresh-tokens`. */
  async refreshTokens(account: Account, name: string): Promise<RefreshToken[]> {
    return readAnswer(RefreshTokens, await this.#send(account, "GET", ["subjects", name, "refresh-tokens"])).refresh_tokens;
  }

  /** End the refresh token `id` of `account`'s subject named `name`: `DELETE /subjects/{name}/refresh-tokens/{id}`. */
  async end(account: Account, name: string, id: string): Promise<void> {
    await this.#send(account, "DELETE", ["subjects", name, "refresh-tokens", id]);
  }

  /** One `request`, as `account`: the token its issuer has `identity.diverge.network` take, had as every token is, the lock let go before the request is made. */
  async #send(account: Account, method: string, segments: readonly string[]): Promise<{ url: string; status: number; body: string }> {
    const from = issuer(account.issuer);
    return request(this.service, from, await this.token(account, from.presents), method, segments, undefined);
  }
}

/** `a` against `b`, by their UTF-8 bytes, as Rust compares strings. */
function compare(a: string, b: string): number {
  return Buffer.compare(Buffer.from(a, "utf8"), Buffer.from(b, "utf8"));
}
