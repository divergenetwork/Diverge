// A notice: one line the viewer says of something it could not do.

import "./links.css";

/** How long a notice stands, in milliseconds. */
const STANDS = 4000;

let shown: { el: HTMLElement; timer: number } | null = null;

/** Say `words` in a line over the window, for `STANDS`; a notice standing already is replaced. */
export function notice(words: string): void {
  if (shown) {
    window.clearTimeout(shown.timer);
    shown.el.remove();
  }
  const el = document.createElement("div");
  el.className = "notice";
  el.setAttribute("role", "status");
  el.textContent = words;
  document.body.append(el);
  const timer = window.setTimeout(() => {
    el.remove();
    shown = null;
  }, STANDS);
  shown = { el, timer };
}
