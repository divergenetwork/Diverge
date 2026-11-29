// @ts-check
import { defineConfig } from "astro/config";

// The Diverge home page (the landing). One static page: everything renders to
// HTML at build time. Unlike the Protocol site it ships a little JavaScript, for
// the pause buttons, the phone gallery and the picture viewers; the menu is a
// popover and needs none. See ../diverge-hero-captures handoff for the design.
export default defineConfig({
  site: "https://diverge.network",
  trailingSlash: "ignore",
  devToolbar: { enabled: false },
  // The landing's own files live under one prefix, so they can never collide
  // with the Registry's paths on the same address (/registry, /auth, /_next).
  // Every style sheet and script ships as its own file (none inline), and no
  // asset becomes a data: URI, so the strict policy in nginx.conf
  // (default-src 'self') allows all of it.
  build: { assets: "_landing", inlineStylesheets: "never" },
  vite: {
    build: { assetsInlineLimit: 0 },
    // The colours come from the repo's shared theme (../diverge-theme/theme.css).
    server: { fs: { allow: [".."] } },
  },
});
