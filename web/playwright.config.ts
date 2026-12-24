import { defineConfig } from "@playwright/test";

const next = "node next.mjs";
const production = "http://localhost:3181";
const development = "http://localhost:3182";

export default defineConfig({
  testDir: "tests/browser",
  forbidOnly: !!process.env.CI,
  workers: 2,
  reporter: "list",
  use: { browserName: "chromium", screenshot: "only-on-failure" },
  projects: [
    { name: "production", testMatch: "production/*.spec.ts", use: { baseURL: production } },
    { name: "development", testMatch: "development/*.spec.ts", use: { baseURL: development }, timeout: 60_000 },
  ],
  webServer: [
    { command: `${next} start -p 3181`, url: production, reuseExistingServer: false },
    { command: `${next} dev -H localhost -p 3182`, url: development, reuseExistingServer: false },
  ],
});
