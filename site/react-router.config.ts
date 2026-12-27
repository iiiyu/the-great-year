import type { Config } from "@react-router/dev/config";
import { readFileSync } from "node:fs";

export default {
  ssr: true,
  // 每一页都预先生成，由 Cloudflare 的静态资源直接送出，Worker 只管找不到的地址
  prerender: () => {
    const site = JSON.parse(readFileSync("app/generated/site.json", "utf8"));
    return [
      "/", "/gallery", "/peoples", "/library", "/figures", "/map", "/works", "/sidestories", "/search", "/novel",
      ...site.galleries.flatMap((g: any) => [`/gallery/${g.slug}`, ...g.items.map((_: unknown, i: number) => `/gallery/${g.slug}/${i + 1}`)]),
      ...site.novels.flatMap((b: any) => [`/novel/${b.slug}`, ...b.chapters.map((c: any) => `/novel/${b.slug}/${c.n}`)]),
      ...site.peoples.map((p: any) => `/peoples/${p.slug}`),
      ...site.docs.map((d: any) => `/library/${d.slug}`),
    ];
  },
} satisfies Config;
