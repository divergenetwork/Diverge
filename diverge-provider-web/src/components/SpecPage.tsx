import type { ReactNode } from "react";

import { Adjacent, type Neighbor } from "./Adjacent";
import { Breadcrumbs, type Crumb, type Menu } from "./Breadcrumbs";
import { MarkdownLink } from "./MarkdownLink";
import { SpecNav, type NavNode } from "./SpecNav";
import { VersionMenu } from "./VersionMenu";

export interface Subsection {
  url: string;
  title: string;
  summary: string;
}

/**
 * One page of the specification, its front page included: the trail,
 * the sidebar (the revision menu and the contents), the article, and
 * where to go next.
 *
 * The contents are one `<details>`: on a phone or tablet its summary,
 * "Contents", opens the list in place; on a desktop the stylesheet
 * hides the summary and shows the list as the sidebar, open or not
 * (Layout.astro). One list either way, so it is in the HTML once.
 *
 * A section with children enumerates them after its prose: the listing
 * is how a reader descends and how a crawler discovers the subtree
 * from the page itself.
 *
 * React as an authoring language and nothing else — this renders once,
 * at build time, and ships as HTML. The article's body arrives as
 * `children`, already rendered from the section's markdown.
 */
export function SpecPage(props: {
  title: string;
  /** The page's heading, where it says more than the trail's last step. */
  heading?: string;
  summary: string;
  markdownUrl: string;
  menu: Menu;
  crumbs: Crumb[];
  nodes: NavNode[];
  current: string;
  previous: Neighbor | null;
  next: Neighbor | null;
  draft: boolean;
  subsections: Subsection[];
  children: ReactNode;
}): ReactNode {
  return (
    <div className="page">
      <div className="doc">
        <Breadcrumbs version={props.menu.current} crumbs={props.crumbs} current={props.title} />
        <aside className="side">
          <VersionMenu
            current={props.menu.current}
            latest={props.menu.latest}
            switches={props.menu.switches}
          />
          <details className="contents">
            <summary>
              <span>Contents</span>
              <span className="chevron" aria-hidden="true">
                ▾
              </span>
            </summary>
            <SpecNav nodes={props.nodes} current={props.current} />
          </details>
        </aside>
        <main>
          <article>
            <h1>{props.heading ?? props.title}</h1>
            <p className="summary">{props.summary}</p>
            {props.draft && (
              <p className="draft" role="note">
                This section is not yet written.
              </p>
            )}
            {props.children}
            {props.subsections.length > 0 && (
              <nav aria-label="Subsections" className="subsections">
                <h2 id="subsections">In this section</h2>
                <ul>
                  {props.subsections.map((subsection) => (
                    <li key={subsection.url}>
                      <a href={subsection.url}>{subsection.title}</a>
                      <p>{subsection.summary}</p>
                    </li>
                  ))}
                </ul>
              </nav>
            )}
            <MarkdownLink url={props.markdownUrl} />
          </article>
          <Adjacent previous={props.previous} next={props.next} />
        </main>
      </div>
    </div>
  );
}
