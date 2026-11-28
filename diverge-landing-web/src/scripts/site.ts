// The landing's one script: moving pictures (play only on screen, pause
// buttons, reduced motion), the phone card gallery, and the picture viewer.
// The menu is a popover and needs nothing here.

const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const phone = matchMedia("(width < 768px)");

/** A pause button shows two bars while its picture plays and a triangle while it's still. */
function setButton(btn: HTMLButtonElement, still: boolean) {
  btn.dataset.state = still ? "still" : "playing";
  const label = btn.getAttribute("aria-label") ?? "";
  btn.setAttribute("aria-label", label.replace(/^(Pause|Play)/, still ? "Play" : "Pause"));
}

/* ---------- moving pictures: play only while on screen */
type Loop = { video: HTMLVideoElement; btn?: HTMLButtonElement; still: boolean; seen: boolean };
const loops: Loop[] = [];
let viewerOpen = false;

function sync(l: Loop) {
  if (l.seen && !l.still && !viewerOpen) {
    l.video.play().catch(() => {
      // The browser said no (Low Power Mode, data saver): show it as still.
      l.still = true;
      if (l.btn) setButton(l.btn, true);
    });
  } else l.video.pause();
}

const watch = new IntersectionObserver((entries) => {
  for (const e of entries) {
    const l = loops.find((x) => x.video === e.target)!;
    l.seen = e.isIntersecting;
    sync(l);
  }
}, { threshold: 0.25 });

for (const video of document.querySelectorAll<HTMLVideoElement>("video[data-loop]")) {
  const btn = video.closest(".has-pause")?.querySelector<HTMLButtonElement>(":scope > .pause") ?? undefined;
  const l: Loop = { video, btn, still: reduced.matches, seen: false };
  loops.push(l);
  if (btn) {
    setButton(btn, l.still);
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      l.still = !l.still;
      setButton(btn, l.still);
      sync(l);
    });
  }
  watch.observe(video);
}

/* ---------- the phone card gallery: one card at a time, on every 4.5 s */
const galleries: { stop(): void }[] = [];
for (const g of document.querySelectorAll<HTMLElement>("[data-gallery]")) {
  const track = g.querySelector<HTMLElement>("[data-track]")!;
  const dots = [...g.querySelectorAll<HTMLElement>(".dot")];
  const btn = g.querySelector<HTMLButtonElement>(":scope > .pause")!;
  const count = dots.length;
  // A copy of the first card at the end, so the loop always moves forward.
  // From 768 the list is a grid and the copy is hidden (CSS: [data-clone]).
  const first = track.firstElementChild!.cloneNode(true) as HTMLElement;
  first.dataset.clone = "";
  first.setAttribute("aria-hidden", "true");
  first.removeAttribute("aria-label");
  track.append(first);

  let still = reduced.matches;
  let seen = false;
  let timer = 0;
  let frame = 0;
  setButton(btn, still);

  const width = () => track.clientWidth + 16;
  const at = () => Math.round(track.scrollLeft / width());
  const paint = () => dots.forEach((d, i) => d.classList.toggle("on", i === at() % count));
  // Landed on the copy of the first card: jump back to the real one.
  const settle = () => { if (at() >= count) track.scrollLeft = 0; paint(); };

  function cancel() {
    cancelAnimationFrame(frame);
    frame = 0;
    track.style.scrollSnapType = "";
  }
  function glide(to: number) {
    const from = track.scrollLeft;
    const t0 = performance.now();
    track.style.scrollSnapType = "none";
    const step = (t: number) => {
      const k = Math.min(1, (t - t0) / 1200);
      const ease = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      track.scrollLeft = from + (to - from) * ease;
      if (k < 1) frame = requestAnimationFrame(step);
      else { cancel(); settle(); }
    };
    frame = requestAnimationFrame(step);
  }
  function plan() {
    clearTimeout(timer);
    if (still || !seen || !phone.matches) return;
    timer = window.setTimeout(() => { settle(); glide((at() + 1) * width()); plan(); }, 4500);
  }
  // A swipe takes over at once: stop any glide and start the count again.
  for (const ev of ["pointerdown", "touchstart", "wheel"]) track.addEventListener(ev, () => { cancel(); plan(); }, { passive: true });
  track.addEventListener("scroll", () => { if (!frame) paint(); }, { passive: true });
  track.addEventListener("scrollend", () => { if (!frame) settle(); });
  btn.addEventListener("click", () => { still = !still; setButton(btn, still); plan(); });
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; plan(); }, { threshold: 0.5 }).observe(g);
  phone.addEventListener("change", plan);
  galleries.push({ stop() { still = true; setButton(btn, true); cancel(); plan(); } });
}

// Turning on "reduce motion" mid-visit stills everything.
reduced.addEventListener("change", () => {
  if (!reduced.matches) return;
  for (const l of loops) { l.still = true; if (l.btn) setButton(l.btn, true); sync(l); }
  for (const g of galleries) g.stop();
});

/* ---------- the viewer: the hero video at every size; on the phone, the pictures too */
const dialog = document.querySelector<HTMLDialogElement>("dialog.viewer")!;
const holder = dialog.querySelector<HTMLElement>(".viewer__media")!;
const inner = dialog.querySelector<HTMLElement>(".viewer__in")!;
const titleEl = dialog.querySelector<HTMLElement>(".viewer__title")!;
const viewerBtn = dialog.querySelector<HTMLButtonElement>(".pause")!;
let viewerLoop: Loop | null = null;

function open(from: HTMLElement) {
  const media = from.querySelector("img, video");
  if (!media) return;
  holder.replaceChildren();
  viewerLoop = null;
  viewerBtn.hidden = true;
  if (media instanceof HTMLVideoElement) {
    const v = media.cloneNode(true) as HTMLVideoElement;
    v.removeAttribute("data-loop");
    v.removeAttribute("aria-label");
    v.muted = true;
    holder.append(v);
    inner.style.setProperty("--ar", String(media.videoWidth / media.videoHeight || 3024 / 1898));
    viewerLoop = { video: v, btn: viewerBtn, still: reduced.matches, seen: true };
    viewerBtn.hidden = false;
    setButton(viewerBtn, viewerLoop.still);
  } else {
    const img = media as HTMLImageElement;
    const big = document.createElement("img");
    big.alt = img.alt;
    if (img.srcset) { big.srcset = img.srcset; big.sizes = "100vw"; }
    big.src = img.currentSrc || img.src;
    holder.append(big);
    inner.style.setProperty("--ar", String(img.naturalWidth / img.naturalHeight || 1.6));
  }
  titleEl.textContent = (from.dataset.title ?? "").replace(/:.*$/, "");
  viewerOpen = true;
  for (const l of loops) sync(l); // the page's own videos rest while the viewer is open
  dialog.showModal();
  if (viewerLoop && !viewerLoop.still) viewerLoop.video.play().catch(() => {});
}

viewerBtn.addEventListener("click", () => {
  if (!viewerLoop) return;
  viewerLoop.still = !viewerLoop.still;
  setButton(viewerBtn, viewerLoop.still);
  if (viewerLoop.still) viewerLoop.video.pause(); else viewerLoop.video.play().catch(() => {});
});

/** Fade out over 0.2 s (none with reduced motion), then close. */
function shut() {
  if (!dialog.open || dialog.classList.contains("closing")) return;
  if (reduced.matches) { dialog.close(); return; }
  dialog.classList.add("closing");
  dialog.addEventListener("animationend", () => { dialog.classList.remove("closing"); dialog.close(); }, { once: true });
}
dialog.addEventListener("cancel", (e) => { e.preventDefault(); shut(); });
dialog.querySelector(".viewer__close")!.addEventListener("click", shut);
dialog.addEventListener("click", (e) => { if (e.target === dialog) shut(); });
dialog.addEventListener("close", () => {
  viewerLoop?.video.pause();
  viewerLoop = null;
  holder.replaceChildren();
  viewerOpen = false;
  for (const l of loops) sync(l);
});

const openers = [...document.querySelectorAll<HTMLElement>("[data-open]")];
function arm() {
  for (const el of openers) {
    if (el.dataset.open !== "phone") continue;
    if (phone.matches) {
      // The name says what the picture shows, so a screen reader hears the alt text.
      const alt = el.dataset.alt ?? el.querySelector("img")?.alt ?? "";
      el.setAttribute("role", "button");
      el.tabIndex = 0;
      el.setAttribute("aria-label", `Open large: ${alt || el.dataset.title}`);
    } else {
      el.removeAttribute("role");
      el.removeAttribute("tabindex");
      el.removeAttribute("aria-label");
    }
  }
}
arm();
phone.addEventListener("change", arm);

for (const el of openers) {
  const go = () => { if (el.dataset.open === "always" || phone.matches) open(el); };
  el.addEventListener("click", go);
  el.addEventListener("keydown", (e) => {
    if (e.target !== el || el.tagName === "BUTTON") return; // keys on a button inside it are that button's
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); }
  });
}
