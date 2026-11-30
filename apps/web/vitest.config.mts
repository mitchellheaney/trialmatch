import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

// Unit tests for server logic only (no DOM, no database, no network).
export default defineConfig({
  resolve: {
    alias: {
      "~": fileURLToPath(new URL("./src", import.meta.url)),
      // `server-only` throws outside a React Server environment; the tests
      // run server code directly in Node, so stub it out.
      "server-only": fileURLToPath(
        new URL("./src/test/serverOnly.ts", import.meta.url),
      ),
    },
  },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
