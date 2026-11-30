// The Install page's script: the version picker, the copy button, and the
// your-platform hint. Without it the page still works: the links point at the
// latest release and the prompt can be selected and copied by hand.

const page = document.querySelector<HTMLElement>(".install");
const picker = document.querySelector<HTMLSelectElement>("#version");

/* ---------- the version: every link, label and the prompt follow the picker */
function setVersion(v: string) {
  for (const el of document.querySelectorAll<HTMLElement>("[data-v]")) el.textContent = v;
  for (const a of document.querySelectorAll<HTMLAnchorElement>("[data-href]")) a.href = a.dataset.href!.replace("{v}", v);
  for (const a of document.querySelectorAll<HTMLElement>("[data-label]")) {
    // Only the downloads carry a {v} label; the nav's tabs use data-label for their width.
    if (a.dataset.label!.includes("{v}")) a.setAttribute("aria-label", a.dataset.label!.replace("{v}", v));
  }
}
picker?.addEventListener("change", () => setVersion(picker.value));
// A browser that restores the form after going back shows the restored choice.
if (picker && page && picker.value !== page.dataset.latest) setVersion(picker.value);

/* ---------- copy: the prompt as one line, as the README gives it */
const copy = document.querySelector<HTMLButtonElement>(".copy");
const status = document.querySelector<HTMLElement>("#copied");
let reset = 0;
async function put(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const t = document.createElement("textarea");
    t.value = text;
    t.setAttribute("readonly", "");
    t.style.position = "fixed";
    t.style.opacity = "0";
    document.body.append(t);
    t.select();
    const ok = document.execCommand("copy");
    t.remove();
    return ok;
  }
}
copy?.addEventListener("click", async () => {
  const paragraphs = [...document.querySelectorAll<HTMLElement>("#prompt p")].map((p) => p.textContent!.trim());
  const ok = await put(paragraphs.join(" "));
  if (status) status.textContent = ok ? "The prompt is on your clipboard, as one line." : "The browser refused the clipboard: select the prompt and copy it.";
  if (!ok) return;
  copy.dataset.state = "copied";
  copy.setAttribute("aria-label", "Copied");
  clearTimeout(reset);
  reset = window.setTimeout(() => {
    copy.dataset.state = "idle";
    copy.setAttribute("aria-label", "Copy the prompt");
  }, 2000);
});

/* ---------- your platform: a hint from the browser, never a choice */
type Ua = { platform?: string; getHighEntropyValues?: (h: string[]) => Promise<{ architecture?: string }> };
async function yours(): Promise<{ os: string; arch: string | null } | null> {
  const ua = navigator.userAgent;
  const data = (navigator as Navigator & { userAgentData?: Ua }).userAgentData;
  const p = (data?.platform ?? "").toLowerCase();
  let os: string | null = null;
  if (p === "macos" || (!p && /Macintosh|Mac OS X/.test(ua) && !/iPhone|iPad|iPod/.test(ua))) os = "macos";
  else if (p === "windows" || (!p && /Windows/.test(ua))) os = "windows";
  else if (p === "linux" || p === "chrome os" || (!p && /Linux|X11|CrOS/.test(ua) && !/Android/.test(ua))) os = "linux";
  if (!os) return null; // phones and tablets: no build to suggest
  let arch: string | null = null;
  try {
    const h = await data?.getHighEntropyValues?.(["architecture"]);
    if (h?.architecture === "arm") arch = "aarch64";
    else if (h?.architecture === "x86") arch = "x86_64";
  } catch { /* not offered: leave it unknown */ }
  if (!arch && /aarch64|arm64/i.test(ua)) arch = "aarch64";
  if (!arch && os === "linux" && /x86_64|amd64/i.test(ua)) arch = "x86_64";
  // Safari and Firefox call every Mac "Intel": the chip stays unknown there.
  return { os, arch };
}
yours().then((y) => {
  if (!y) return;
  for (const a of document.querySelectorAll<HTMLElement>(".choice[data-os]")) {
    if (a.dataset.os === y.os && (y.arch === null || a.dataset.arch === y.arch)) a.dataset.yours = "";
  }
});
