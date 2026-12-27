import { defineConfig } from "cf/config";
import * as entrypoint from "./workers/app.ts" with { type: "cf-worker" };

export default defineConfig({
  worker: {
    name: "dachun",
    entrypoint,
    compatibilityDate: "2026-12-01",
    // 地址一律不带尾斜杠，与站内链接一致
    assets: { htmlHandling: "drop-trailing-slash" },
    observability: { enabled: true },
  },
});
