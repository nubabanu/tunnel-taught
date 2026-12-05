import { defineConfig } from "vitest/config";

export default defineConfig({
  // Relative asset paths: the built site works from whatever folder it is served from.
  base: "./",
  test: {
    projects: [
      { test: { name: "fast", include: ["tests/*.test.ts"] } },
      // Two full tunnel runs on the processor take about a minute.
      { test: { name: "slow", include: ["tests/slow/*.test.ts"], testTimeout: 300_000 } },
    ],
  },
});
