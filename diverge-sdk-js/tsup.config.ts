import { defineConfig } from "tsup";

// One ESM bundle. The package is `type: module` and nothing else: a
// CommonJS build would be a second copy of every module with its own
// identity, which is the dual-package hazard, and Node 22 requires an
// ES module from CommonJS without one. The declarations are emitted
// beside it by TypeScript itself (`tsconfig.build.json`), one `.d.ts`
// per source file: TypeScript 7 ships no compiler API for a bundler
// to drive.
//
// Two entries over one module graph, so a module both reach is one
// chunk and one identity: `index`, which runs anywhere — a browser
// page, a webview, Node — and `node`, what only a Node host has: the
// filesystem, processes, the OS's file locks, a listening socket.
// Node's own modules are left to Node, and nothing `index` reaches
// may import one: see `src/node.ts`.
export default defineConfig({
  entry: ["src/index.ts", "src/node.ts"],
  external: [/^node:/],
  format: ["esm"],
  dts: false,
  target: "es2022",
  platform: "neutral",
  sourcemap: true,
  clean: true,
});
