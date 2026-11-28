import type { ReactNode } from "react";

export interface Neighbor {
  url: string;
  title: string;
}

/**
 * The footer nav on every page: the section before on the left, the
 * section after on the right, either absent at the ends, each under a
 * small "Previous" or "Next". Shared by the front page and every
 * section, so the shape is decided once.
 */
export function Adjacent(props: {
  previous: Neighbor | null;
  next: Neighbor | null;
}): ReactNode {
  return (
    <nav aria-label="Adjacent sections" className="adjacent">
      {props.previous ? (
        <a rel="prev" href={props.previous.url}>
          <span className="label">Previous</span>
          <span className="title">← {props.previous.title}</span>
        </a>
      ) : (
        <span />
      )}
      {props.next ? (
        <a rel="next" href={props.next.url}>
          <span className="label">Next</span>
          <span className="title">{props.next.title} →</span>
        </a>
      ) : (
        <span />
      )}
    </nav>
  );
}
