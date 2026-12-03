// A login waiting for a person, for an account kept in a file.

import * as file_lock from "../file_lock/index.js";
import type { Account } from "./account.js";
import type { Accounts } from "./accounts.js";
import { AccountError } from "./error.js";
import type { Device } from "./login.js";
import { writeRecord } from "./record.js";

/** A login begun for the `Accounts`: what to show the person, and the `Device` the wait is on. */
export class Pending {
  /** The code the person enters. */
  readonly user_code: string;
  /** Where the person enters it: the issuer's own page. */
  readonly verification_uri: string;
  /** Where the person need not enter it, where the issuer gives one. */
  readonly verification_uri_complete: string | null;
  /** The seconds the code is good for. */
  readonly expires_in: number;
  readonly #accounts: Accounts;
  readonly #device: Device;

  /** Made by `Accounts.login`. */
  constructor(accounts: Accounts, device: Device) {
    this.user_code = device.user_code;
    this.verification_uri = device.verification_uri;
    this.verification_uri_complete = device.verification_uri_complete;
    this.expires_in = device.expires_in;
    this.#accounts = accounts;
    this.#device = device;
  }

  /**
   * Wait for the person to decide — see `Device.wait` — and write the
   * account an approval is, replacing one already there: under its
   * lock, taken here, once the account is known, and let go once the
   * file is written. Any other ending writes nothing.
   */
  async wait(): Promise<Account> {
    const issuer = this.#device.issuer();
    const { id, tokens } = await this.#device.wait();
    const account: Account = { issuer: issuer.name, id };
    const paths = this.#accounts.paths(account);
    let held: file_lock.Held;
    try {
      held = await file_lock.waitExclusive(paths.lock);
    } catch (error) {
      throw new AccountError({ kind: "lock" }, error);
    }
    try {
      await writeRecord(paths, { issuer: account.issuer, id, ...tokens });
    } finally {
      await held.release();
    }
    return account;
  }
}
