import type { ReactNode } from "react";

import type { Switch } from "../spec";

/**
 * The revision selector at the top of the sidebar: a native
 * `<details>` — the summary names the revision this page belongs to,
 * and the list that opens over the page beneath it links every
 * revision the site holds, to this page where the revision has it and
 * to the revision's root where it does not. The latest is marked.
 * No script: the disclosure is the browser's own.
 */
export function VersionMenu(props: {
  current: string;
  latest: string;
  switches: Switch[];
}): ReactNode {
  return (
    <details className="versions">
      <summary>
        <span>Specification {props.current}</span>
        <span className="chevron" aria-hidden="true">
          ▾
        </span>
      </summary>
      <ul>
        {props.switches.map((entry) => (
          <li key={entry.version}>
            <a
              href={entry.url}
              aria-current={entry.version === props.current ? "page" : undefined}
            >
              {entry.version}
              {entry.version === props.latest && <span className="tag"> latest</span>}
            </a>
          </li>
        ))}
      </ul>
    </details>
  );
}
