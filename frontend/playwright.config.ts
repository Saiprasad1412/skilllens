import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  use: {
    launchOptions: {
      args: [
        "--disable-background-networking",
        "--disable-sync",
        "--disable-crash-reporter",
      ],
    },
  },
});
