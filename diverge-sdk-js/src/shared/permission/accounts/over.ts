// What is done to accounts that exist.

import { z } from "zod";

/**
 * The actions over accounts that exist, which a grant reaches as far as its `within` says.
 * Snake case on the wire: `"get"`, `"list"`, `"delete"`, `"edit"`, `"logs"`, `"disconnect"`, `"request"`,
 * and the `"agents_…"` actions over the agents an account holds:
 * `"agents_list"`, `"agents_get"`, `"agents_create"`, `"agents_renew"`,
 * `"agents_delete"`, `"agents_tag"`, `"agents_untag"`, `"agents_attach"`,
 * `"agents_detach"`. An `agents_…` action reaches an account as every
 * other does, and allows that action over the agents it holds. A role
 * grant whose `within` is `{"self":true}` reaches the account that
 * holds it, and no other: the agents an account holds of its own.
 *
 * - `get`: Get one, as `accounts.get` does.
 * - `list`: List them, as `accounts.list` does; the list sends what the grant reaches.
 * - `delete`: Delete one, as `accounts.delete` does.
 * - `edit`: Change one, as `accounts.edit` does.
 * - `logs`: Read one's command log, as `logs` does.
 * - `disconnect`: Close every connection a client has as one, as `accounts.disconnect` does.
 * - `request`: Make a request of them, as `requests.create` does: a request is made of an account it addresses — by itself, by a tag, or as one of all — only where the grant reaches it.
 * - `agents_list`: List the agents one holds, as `accounts.agents.list` does; the list sends the agents of the accounts the grant reaches.
 * - `agents_get`: Get one agent one holds, as `accounts.agents.get` does, over an agent the account holds.
 * - `agents_create`: Hold an agent for one, or renew one it holds, as `accounts.agents.create` does, over an agent the account holds.
 * - `agents_renew`: Renew one agent one holds, as `accounts.agents.renew` does, over an agent the account holds.
 * - `agents_delete`: Delete one agent one holds, as `accounts.agents.delete` does, over an agent the account holds.
 * - `agents_tag`: Put tags on one agent one holds, as `accounts.agents.tag` does, over an agent the account holds.
 * - `agents_untag`: Take tags off one agent one holds, as `accounts.agents.untag` does, over an agent the account holds.
 * - `agents_attach`: Attach a tool to one agent one holds, as `accounts.agents.attach` does, over an agent the account holds; the tool must also be one the grants allow connecting to.
 * - `agents_detach`: Detach a tool from one agent one holds, as `accounts.agents.detach` does, over an agent the account holds.
 */
export const Over = z.enum(["get", "list", "delete", "edit", "logs", "disconnect", "request", "agents_list", "agents_get", "agents_create", "agents_renew", "agents_delete", "agents_tag", "agents_untag", "agents_attach", "agents_detach"]);
export type Over = z.infer<typeof Over>;
