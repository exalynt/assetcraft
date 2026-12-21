import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

/*
 * While developing, the dev server passes requests for the game on to a running
 * `assetcraft canvas --no-open`: ASSETCRAFT_CANVAS, or else the port it starts at.
 * The canvas only answers its own page, so they're made to look like that page's.
 */
const canvas = process.env.ASSETCRAFT_CANVAS ?? "http://127.0.0.1:4747";
const proxy = { target: canvas, changeOrigin: true, headers: { Origin: canvas } };

export default defineConfig({
  plugins: [react()],
  /* The logo is only in docs/logo, outside this folder, which the dev server has to be told it can read. */
  server: { proxy: { "/api": proxy, "/file": proxy }, fs: { allow: [".", "../docs/logo"] } },
  build: {
    /* In the Python package, and committed, since installing it builds nothing. Names without a hash, so git sees one file change. */
    outDir: "../assetcraft/canvas/app",
    emptyOutDir: true,
    assetsInlineLimit: 0,
    chunkSizeWarningLimit: 1000, // it comes from this computer
    rolldownOptions: { output: { entryFileNames: "[name].js", chunkFileNames: "[name].js", assetFileNames: "[name][extname]" } },
  },
  test: { include: ["src/**/*.test.ts"] },
});
