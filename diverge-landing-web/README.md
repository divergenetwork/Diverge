# diverge-landing-web

The Diverge home page: <https://diverge.network>.

One page, rendered to static HTML at build time with Astro. Unlike
`diverge-provider-web` it ships one small script
(`src/scripts/site.ts`): the loops play only while on screen, the
pause buttons, the phone gallery and the picture viewer. The menu is a
popover and needs none. Without the script the page still reads whole;
the videos show their first frame.

```sh
pnpm --filter diverge-landing-web dev
pnpm --filter diverge-landing-web build
```

The container, built from the workspace root as the Protocol site's is:

```sh
podman build -f diverge-landing-web/Containerfile -t localhost/diverge-landing-web .
podman run --rm --read-only --tmpfs /tmp -p 8080:8080 localhost/diverge-landing-web
```

`cloudbuild.yaml` builds the same image and deploys it to Cloud Run as
`diverge-landing-web`.

## Where it lives on diverge.network

The page shares the address with the Registry. The router in front
sends this service exactly these paths, and everything else stays the
Registry's:

| Path | What it is |
| --- | --- |
| `/` | the page |
| `/_landing/*` | every file the page loads, under one prefix so none can collide with the Registry's (`/registry`, `/auth`, `/_next` ...) |
| `/robots.txt`, `/sitemap.xml`, `/llms.txt` | for search engines and agents |

The Registry redirects `/` to `/registry` today; that redirect goes
when this ships.

## The security policy

`nginx.conf` allows scripts, styles, pictures, videos and fonts from
this site only, and nothing inline. The build keeps that true:
`inlineStylesheets: "never"` and `assetsInlineLimit: 0` in
`astro.config.mjs` make every style sheet, script and small picture its
own file. A `<script is:inline>`, a `style="..."` attribute or a
`data:` picture would be blocked. `astro dev` and `astro preview` don't
send the policy, so check a change like that in the container.

## Files

- `src/pages/index.astro`: the page and the picture viewer.
- `src/components/`: `Nav`, `Hero`, `Sections`, `Footer`, `Logo`.
- `src/styles/site.css`: the sizes for each drawn width (390, 768,
  1280, 1440, 1920), on the shared colours in `../diverge-theme`.
- `src/assets/`: pictures the build resizes to WebP under hashed names.
- `public/_landing/`: files that keep their names: the videos, the icons
  and the share picture.

The nav is the same bar as the Protocol site's
(`diverge-provider-web/src/components/SiteNav.astro`); change both
together.

## A new hero recording

The hero files are named by role, so a new take is a swap with no code
change:

1. `public/_landing/media/hero-loop.mp4`: the loop at full size (3024
   wide, H.264, no sound, `+faststart`).
2. `public/_landing/media/hero-loop-1512.mp4`: the same at half size,
   for screens under 1280:
   `ffmpeg -i hero-loop.mp4 -vf scale=1512:-2 -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart -an hero-loop-1512.mp4`
3. `src/assets/posters/hero-poster.jpg`: its first frame, which the
   build turns into a WebP:
   `ffmpeg -i hero-loop.mp4 -frames:v 1 -q:v 3 hero-poster.jpg`

The videos keep their names, so a browser that already has the old one
may show it for up to an hour.
