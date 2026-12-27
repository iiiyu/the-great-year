import { execFile } from "node:child_process";
import path from "node:path";
import { cloudflare } from "@cloudflare/vite-plugin";
import { reactRouter } from "@react-router/dev/vite";
import { defineConfig, type Plugin } from "vite";

// 开发时盯着仓库里的文字和画，一改就重编内容
function repository(): Plugin {
  const root = path.resolve(import.meta.dirname, "..");
  const dirs = ["world", "stories", "works/art", "works/music", "works/companion", "works/film/shankou"].map((d) => path.join(root, d));
  let timer: NodeJS.Timeout | undefined;
  return {
    name: "repository-content",
    apply: "serve",
    configureServer(server) {
      server.watcher.add([...dirs, path.join(import.meta.dirname, "content.config.mjs")]);
      server.watcher.on("all", (_event, file) => {
        if (!dirs.some((d) => file.startsWith(d)) && !file.endsWith("content.config.mjs")) return;
        clearTimeout(timer);
        timer = setTimeout(() => execFile("node", ["scripts/content.mjs"], { cwd: import.meta.dirname }, (error, out, err) => {
          server.config.logger.info(error ? err : out.trim());
          if (!error) server.ws.send({ type: "full-reload" });
        }), 400);
      });
    },
  };
}

export default defineConfig({
  plugins: [cloudflare({ viteEnvironment: { name: "ssr" } }), reactRouter(), repository()],
  resolve: { alias: { "~": path.resolve(import.meta.dirname, "app") } },
  server: { fs: { allow: [".."] } },
});
