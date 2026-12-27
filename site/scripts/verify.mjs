// 构建完再查一遍：不公开的内容没有漏进去，站内链接都有落点。
import { readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as config from "../content.config.mjs";

const OUT = fileURLToPath(new URL("../.cloudflare/output/v1/workers/default", import.meta.url));
const files = (await readdir(OUT, { recursive: true, withFileTypes: true })).filter((e) => e.isFile()).map((e) => path.join(e.parentPath, e.name));
const fail = [];
const pages = new Map();
for (const f of files) {
  if (config.forbidden.some((x) => f.includes(x))) fail.push(`不公开的文件：${f}`);
  if (!/\.(html|json|js|data|css)$/.test(f)) continue; // 源码映射只留在本机排错，不上传
  const text = await readFile(f, "utf8");
  if (/\/Users\//.test(text) || config.forbidden.some((x) => text.includes(`/${x}`))) fail.push(`写着不公开的路径：${path.relative(OUT, f)}`);
  if (f.endsWith("index.html")) pages.set("/" + path.relative(path.join(OUT, "assets"), path.dirname(f)), text);
}
const assets = new Set(files.map((f) => "/" + path.relative(path.join(OUT, "assets"), f)));
let links = 0;
for (const [from, html] of pages) {
  for (const [, raw] of html.matchAll(/<a[^>]*?href="(\/[^"]*|#[^"]*)"/g)) {
    links++;
    const [p, hash] = decodeURI(raw.replaceAll("&amp;", "&")).split("#");
    const target = p ? p.split("?")[0].replace(/(.)\/$/, "$1") : from;
    if (assets.has(target)) continue;
    const page = pages.get(target);
    if (page === undefined) fail.push(`断链：${from} → ${raw}`);
    else if (hash && hash !== "main" && !page.includes(`id="${hash}"`)) fail.push(`缺小节：${from} → ${decodeURI(raw)}`);
  }
}
if (!pages.size) fail.push("没有生成任何页面");
if (fail.length) { console.error([...new Set(fail)].slice(0, 40).join("\n")); process.exit(1); }
const origin = (process.env.VITE_SITE_ORIGIN ?? "").replace(/\/$/, "");
if (origin) {
  const urls = [...pages.keys()].sort().map((p) => `<url><loc>${origin}${encodeURI(p)}</loc></url>`);
  await writeFile(path.join(OUT, "assets/sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join("\n")}\n</urlset>\n`);
  await writeFile(path.join(OUT, "assets/robots.txt"), `User-agent: *\nAllow: /\nSitemap: ${origin}/sitemap.xml\n`);
}
console.log(`验过 ${pages.size} 页、${links} 条站内链接，没有断链，没有不公开的内容。`);
