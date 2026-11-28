import type { ReactNode } from "react";

import type { Switch } from "../spec";

export interface Crumb {
  url: string;
  label: string;
}

/** The revision this page belongs to, the latest, and where this page is in every other. */
export interface Menu {
  current: string;
  latest: string;
  switches: Switch[];
}

/**
 * The trail above every page's title: the revision first, then where
 * this page sits, ending in the page itself. Shared by every revision's
 * front page and every section, so the shape is decided once. The
 * revision menu itself sits in the sidebar (`VersionMenu`).
 */
export function Breadcrumbs(props: {
  version: string;
  crumbs: Crumb[];
  current: string;
}): ReactNode {
  return (
    <header className="trail">
      <nav aria-label="Breadcrumbs">
        <ol className="crumbs">
          <li>
            <a href={`/${props.version}/`}>Specification {props.version}</a>
          </li>
          {props.crumbs.map((crumb) => (
            <li key={crumb.url}>
              <a href={crumb.url}>{crumb.label}</a>
            </li>
          ))}
          <li aria-current="page">{props.current}</li>
        </ol>
      </nav>
    </header>
  );
}
