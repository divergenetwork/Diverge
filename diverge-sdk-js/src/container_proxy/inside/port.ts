// The port the program listens on, and the proxy dials.

/** The port the program listens on when the environment does not say otherwise. */
export const DEFAULT_PORT = 8080;

/** The environment variable that names another port. */
export const PORT_VARIABLE = "PORT";

/** The environment, where the runtime has one: Node's and Bun's `process.env`, Deno's `Deno.env`; none in a browser. */
interface Runtime {
  readonly process?: { readonly env?: Readonly<Record<string, string | undefined>> };
  readonly Deno?: { readonly env?: { get(name: string): string | undefined } };
}

/** `name` in the runtime's environment, or `undefined` where it is unset or there is no environment to read. */
function variable(name: string): string | undefined {
  const runtime = globalThis as Runtime;
  try {
    return runtime.process?.env?.[name] ?? runtime.Deno?.env?.get(name);
  } catch {
    // Deno without `--allow-env` throws rather than answering.
    return undefined;
  }
}

/**
 * The port `value` names, by the rules of `port`: a decimal number in
 * `1..=65535`, a leading `+` allowed as an unsigned integer's parse
 * allows one, no surrounding whitespace; anything else `DEFAULT_PORT`.
 */
export function portOf(value: string | undefined): number {
  if (value === undefined || !/^\+?[0-9]+$/.test(value)) {
    return DEFAULT_PORT;
  }
  const port = Number(value);
  return port >= 1 && port <= 65535 ? port : DEFAULT_PORT;
}

/**
 * The port the program listens on, and the proxy dials.
 *
 * `DEFAULT_PORT`, `8080`, unless the environment names another in
 * `PORT_VARIABLE` — `PORT`, the name every platform already uses — and
 * names a valid one. The program binds it; the proxy dials it; both
 * read the same environment, so the number is never written in two
 * places. The rules, in order:
 *
 * 1. `PORT_VARIABLE` set, and its value a decimal number in
 *    `1..=65535`: that number. Surrounding whitespace is not part of a
 *    number, and is not tolerated.
 * 2. Otherwise — unset, empty, not a number, `0`, or out of range —
 *    `DEFAULT_PORT`.
 *
 * Read every time it is called: the environment is the source, and
 * nothing here caches it. The environment is read from whichever the
 * runtime has — Node's and Bun's `process.env`, Deno's `Deno.env` —
 * through `globalThis`, so this module imports nothing of any one
 * runtime; where there is none, as in a browser, rule 2 holds.
 */
export function port(): number {
  return portOf(variable(PORT_VARIABLE));
}
