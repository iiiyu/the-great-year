// 把仓库里的文字、画、图解编成网站用的数据。每次 dev / build 都会先跑。
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { copyFile, mkdir, readFile, readdir, rm, stat, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";
import { unified } from "unified";
import remarkParse from "remark-parse";
import remarkGfm from "remark-gfm";
import remarkRehype from "remark-rehype";
import rehypeRaw from "rehype-raw";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import rehypeStringify from "rehype-stringify";
import { visit, SKIP } from "unist-util-visit";
import { toString } from "hast-util-to-string";
import * as config from "../content.config.mjs";

const SITE = fileURLToPath(new URL("..", import.meta.url));
const ROOT = path.resolve(SITE, "..");
const OUT = path.join(SITE, "app/generated");
const MEDIA = path.join(SITE, "public/media");
const PUBLIC_ONLY = process.env.SITE_SCOPE === "public";
const WIDTHS = [480, 960, 1600];

const posix = path.posix;
const abs = (file) => path.join(ROOT, file);
const guard = (file) => {
  if (config.forbidden.some((x) => file.includes(x))) throw new Error("碰到不公开的目录，停止构建");
  return file;
};
const read = (file) => readFile(abs(guard(file)), "utf8");
const slugify = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}_\s-]/gu, "").trim().replace(/\s/g, "-");
const plain = (md) => md.replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[*`]/g, "").replace(/<[^>]+>/g, " ").trim();

function updated(file) {
  try {
    return execFileSync("git", ["log", "-1", "--format=%cs", "--", file], { cwd: ROOT, encoding: "utf8" }).trim() || null;
  } catch { return null; }
}

// ---------- 图与声 ----------
const kept = new Set();
const cache = new Map();
async function media(file, alt = "") {
  guard(file);
  if (!cache.has(file)) cache.set(file, build(file));
  return { ...(await cache.get(file)), alt };
}
async function build(file) {
  const data = await readFile(abs(file));
  const hash = createHash("sha256").update(data).digest("hex").slice(0, 12);
  const ext = path.extname(file).toLowerCase();
  if (ext === ".svg") {
    if (!file.startsWith("world/")) throw new Error(`${file}：作品里的图请用 png、jpg 或 webp，SVG 能带脚本，不收`);
    const name = `${hash}.svg`;
    kept.add(name);
    await writeFile(path.join(MEDIA, name), data);
    const head = data.subarray(0, 600).toString();
    const box = head.match(/viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"/);
    return { src: `/media/${name}`, width: Math.round(+box[1]), height: Math.round(+box[2]) };
  }
  const image = sharp(data);
  const { width, height } = await image.metadata();
  const widths = [...new Set(WIDTHS.map((w) => Math.min(w, width)).concat(width > 1600 && width <= 3400 ? width : []))];
  const srcset = [];
  for (const w of widths) {
    const name = `${hash}-${w}.webp`, out = path.join(MEDIA, name);
    kept.add(name);
    if (!existsSync(out)) await sharp(data).resize({ width: w }).webp({ quality: w <= 480 ? 78 : 84, effort: 4 }).toFile(out);
    srcset.push([`/media/${name}`, w]);
  }
  return { src: srcset.at(-1)[0], srcset: srcset.map(([u, w]) => `${u} ${w}w`).join(", "), width, height };
}
async function copy(file) {
  const data = await readFile(abs(guard(file)));
  const name = createHash("sha256").update(data).digest("hex").slice(0, 12) + path.extname(file);
  kept.add(name);
  await copyFile(abs(file), path.join(MEDIA, name));
  return `/media/${name}`;
}

// ---------- 文档 ----------
const docs = config.docs.filter((d) => !(PUBLIC_ONLY && d.backstage));
const bySource = new Map(docs.map((d) => [d.file, d]));

function resolve(from, href) {
  if (/^[a-z]+:|^\/\//i.test(href)) return { external: href };
  const [p, hash = ""] = decodeURI(href).split("#");
  const target = p ? posix.normalize(posix.join(posix.dirname(from), p)).replace(/\/$/, "") : from;
  const anchor = hash ? "#" + slugify(hash) : "";
  const doc = bySource.get(target);
  if (doc) return { to: `/library/${doc.slug}${anchor}` };
  if (config.aliases[target]) return { to: config.aliases[target] };
  return { file: target };
}

// 正文可能来自别人的 PR：只放行寻常标签，脚本、事件和 javascript: 链接一律去掉
const SAFE = { ...defaultSchema, clobberPrefix: "" };

async function compile(file, source) {
  const processor = unified().use(remarkParse).use(remarkGfm).use(remarkRehype, { allowDangerousHtml: true }).use(rehypeRaw).use(rehypeSanitize, SAFE);
  const tree = await processor.run(processor.parse(source));
  const toc = [], blocks = [], jobs = [], used = new Map();
  let title = "", current = { id: "", heading: "", text: "" };
  visit(tree, "element", (node, index, parent) => {
    if (/^h[1-6]$/.test(node.tagName)) {
      const text = toString(node).trim();
      if (node.tagName === "h1" && !title) { title = text; parent.children.splice(index, 1); return [SKIP, index]; }
      let id = slugify(text), n = used.get(id) ?? 0;
      used.set(id, n + 1);
      if (n) id += `-${n}`;
      node.properties.id = id;
      if (node.tagName === "h2" || node.tagName === "h3") toc.push({ id, text, level: +node.tagName[1] });
      if (current.text) blocks.push(current);
      current = { id, heading: text, text: "" };
    } else if (["p", "li", "tr", "blockquote"].includes(node.tagName) && !["li", "blockquote"].includes(parent?.tagName)) {
      const cells = node.tagName === "tr" ? node.children.filter((c) => c.type === "element").map((c) => toString(c)).join("　") : toString(node);
      current.text += cells.replace(/\s+/g, " ").trim() + "\n";
    }
    if (node.tagName === "a" && node.properties.href) {
      const link = resolve(file, node.properties.href);
      if (link.external) Object.assign(node.properties, { target: "_blank", rel: "noreferrer" });
      else if (link.to) node.properties.href = link.to;
      else if (/\.(png|jpe?g|webp|svg)$/i.test(link.file)) jobs.push(media(link.file).then((m) => { node.properties.href = m.src; }));
      else { node.tagName = "span"; node.properties = { className: ["unlinked"] }; }
    }
    if (node.tagName === "img") {
      const target = resolve(file, node.properties.src ?? "").file;
      if (!target) throw new Error(`${file}：图要放在仓库里，不能引外面的网址`);
      if (!existsSync(abs(target))) throw new Error(`${file}：没有这张图 ${target}`);
      jobs.push(media(target, node.properties.alt).then((m) => {
        Object.assign(node.properties, { src: m.src, srcSet: m.srcset, sizes: m.srcset && "(min-width: 60rem) 46rem, 92vw", width: m.width, height: m.height, loading: "lazy", decoding: "async" });
      }));
    }
    if (node.tagName === "table" && !(parent.properties?.className ?? []).includes("table")) {
      parent.children[index] = { type: "element", tagName: "div", properties: { className: ["table"], tabIndex: 0 }, children: [node] };
    }
  });
  if (current.text) blocks.push(current);
  // 篇首那行“甲 · 乙 · 丙”是仓库里的导航，网站自有导航
  const first = tree.children.findIndex((n) => n.type === "element");
  if (first >= 0 && tree.children[first].tagName === "p") {
    const kids = tree.children[first].children;
    const rest = kids.filter((k) => k.type === "text").map((k) => k.value).join("").replace(/[\s·　|，。]/g, "");
    if (kids.some((k) => k.type === "element") && !rest && kids.every((k) => k.type === "text" || ["a", "span"].includes(k.tagName))) tree.children.splice(first, 1);
  }
  await Promise.all(jobs);
  const html = unified().use(rehypeStringify).stringify(tree);
  return { title, html, toc, blocks };
}

function cut(source, heading) {
  const at = source.search(new RegExp(`^## ${heading}\\s*$`, "m"));
  return at < 0 ? source : source.slice(0, at);
}

const veil = (d) => d.spoils ?? (d.backstage ? "是幕后资料，写着书里人不知道的事。" : "");

async function walk(dir) {
  const found = [];
  for (const e of await readdir(abs(dir), { withFileTypes: true })) {
    if (config.forbidden.includes(e.name)) continue;
    const p = posix.join(dir, e.name);
    if (e.isDirectory()) found.push(...(await walk(p)));
    else if (e.name.endsWith(".md")) found.push(p);
  }
  return found;
}

async function main() {
  await rm(OUT, { recursive: true, force: true });
  await mkdir(path.join(OUT, "docs"), { recursive: true });
  await mkdir(MEDIA, { recursive: true });

  const known = new Set([...config.docs.map((d) => d.file), ...config.ignore]);
  const missing = (await Promise.all(config.covered.map(walk))).flat().filter((f) => !known.has(f));
  if (missing.length) throw new Error(`这些文字还没有登记到 site/content.config.mjs：\n  ${missing.join("\n  ")}`);

  // 文字
  const index = [], search = [];
  for (const [i, d] of docs.entries()) {
    let source = await read(d.file);
    if (PUBLIC_ONLY && d.file === config.figures.file) {
      source = cut(source, config.figures.backstageFrom).replace(/^- \*\*裁定用的数\*\*.*$/m, "");
    }
    const page = await compile(d.file, source);
    const title = d.title ?? page.title;
    const lead = plain(source.split("\n").find((l) => l.length > 24 && !/^[#|>\-![*]/.test(l)) ?? "").slice(0, 110);
    const meta = { slug: d.slug, section: d.section, title, lead, words: (page.html.replace(/<[^>]+>/g, "").match(/\p{Script=Han}/gu) ?? []).length, updated: updated(d.file), backstage: !!d.backstage, spoils: veil(d) };
    index.push(meta);
    for (const b of page.blocks) search.push({ s: d.slug, t: title, i: b.id, h: b.heading, x: b.text.trim(), ...(meta.spoils && { v: 1 }) });
    const near = (j) => docs[j] && { slug: docs[j].slug, title: docs[j].title ?? path.basename(docs[j].file, ".md") };
    await writeFile(path.join(OUT, "docs", `${d.slug}.json`), JSON.stringify({ ...meta, html: page.html, toc: page.toc, prev: near(i - 1) ?? null, next: near(i + 1) ?? null }));
  }

  // 画集
  const galleries = [];
  for (const g of config.galleries) {
    const source = await read(g.file), dir = posix.dirname(g.file), items = [];
    if (g.stills) {
      for (const m of source.matchAll(/!\[([^\]]+)\]\(([^)]+)\)<br>/g)) items.push({ title: m[1], place: "", text: "", scene: "", image: await media(posix.join(dir, m[2]), `设定片剧照：${m[1]}`), refs: [] });
    } else {
      for (const part of source.split(/^## /m).slice(1)) {
        const head = part.match(/^\d+　(.+)/), img = part.match(/!\[([^\]]*)\]\(([^)]+)\)/);
        if (!head || !img) continue;
        const cap = part.match(/^\*\*(.+?)\*\*　(.+)$/m);
        if (PUBLIC_ONLY && cap?.[1] === "裁定用") continue;
        const refs = [...part.matchAll(/\[([^\]]+)\]\(([^)]+\.md[^)]*)\)/g)].map((m) => resolve(g.file, m[2]).to).filter((t) => t?.startsWith("/library/"))
          .map((to) => ({ to, title: docs.find((d) => to === `/library/${d.slug}`) })).filter((r) => r.title).map((r) => ({ to: r.to, title: r.title.title ?? path.basename(r.title.file, ".md") }));
        items.push({ title: head[1].trim(), place: cap?.[1] ?? "", text: plain(cap?.[2] ?? ""), scene: plain(part.match(/^画面：(.+)$/m)?.[1] ?? ""), image: await media(posix.join(dir, img[2]), `${head[1].trim()}：${plain(cap?.[2] ?? "")}`), refs });
      }
    }
    if (!items.length) throw new Error(`${g.file} 里没有读到图`);
    galleries.push({ slug: g.slug, title: g.title, kind: g.kind, intro: g.intro, spoils: g.spoils ?? "", items });
  }

  // 图解
  let fig = await read(config.figures.file);
  const backstageAt = fig.search(new RegExp(`^## ${config.figures.backstageFrom}`, "m"));
  const figures = [];
  let group = "";
  for (const m of fig.matchAll(/^(##) (.+)$|^### (\d+)　(.+)\n+!\[[^\]]*\]\(([^)]+)\)/gm)) {
    if (m[1]) { group = m[2]; continue; }
    const backstage = m.index > backstageAt;
    if (backstage && PUBLIC_ONLY) continue;
    figures.push({ n: +m[3], title: m[4].trim(), group, backstage, image: await media(posix.join(posix.dirname(config.figures.file), m[5]), m[4].trim()), to: `/library/${config.figures.doc}#${slugify(`${m[3]}　${m[4].trim()}`)}` });
  }

  // 六族
  const p = config.peoples, sheet = await read(p.index), peoples = [];
  for (const r of p.list) {
    const part = sheet.split(/^## /m).find((s) => s.startsWith(r.name + "\n")) ?? "";
    const notes = [...part.matchAll(/^\*\*(.+?)\*\*　(.+)$/gm)].map((m) => plain(m[2]));
    const people = [];
    for (const [i, sex] of ["女", "男"].entries()) {
      const views = [];
      for (const v of p.views) views.push({ id: v.id, title: v.title, image: await media(posix.join(p.dir, v.path, `${r.name}-${sex}.webp`), `${r.name}${sex}子，${v.title}`) });
      people.push({ sex, height: r.heights[i], note: notes[sex === "男" ? 0 : 1] ?? "", views });
    }
    peoples.push({ slug: r.slug, name: r.name, home: r.home, line: r.line, doc: r.doc, folk: r.folk, people });
  }

  // 小说
  const novels = [], pad = (n, w) => String(n).padStart(w, "0");
  await rm(path.join(OUT, "novel"), { recursive: true, force: true });
  for (const book of config.novels) {
    const toc = JSON.parse(await read(`${book.dir}/目录.json`)), chapters = [];
    if (!toc.published) continue;
    if (toc.published > toc.volumes.at(-1).to) throw new Error(`${book.dir}/目录.json：published 是 ${toc.published}，末卷的 to 只到 ${toc.volumes.at(-1).to}。写多了就把 to 也改大`);
    await mkdir(path.join(OUT, "novel", book.slug), { recursive: true });
    for (let n = 1; n <= toc.published; n++) {
      const vol = toc.volumes.find((v) => n >= v.from && n <= v.to);
      const file = `${book.dir}/卷${pad(vol.n, 2)}/第${pad(n, 3)}章.md`;
      if (!existsSync(abs(file))) throw new Error(`没有 ${file}。目录.json 的 published 说已写好 ${toc.published} 章`);
      const source = (await read(file)).replace(/<!--[\s\S]*?-->/g, "").trim();
      const page = await compile(file, source);
      if (page.html.includes("<!--")) throw new Error(`${file} 还留着注释`);
      const title = page.title.replace(/^第\s*\d+\s*章\s*/, "");
      const words = (source.match(/\p{Script=Han}/gu) ?? []).length;
      chapters.push({ n, title, volume: vol.n, words });
      search.push({ s: `novel/${book.slug}/${n}`, t: `${toc.title}　第 ${n} 章`, i: "", h: title, x: plain(source.replace(/^#.*$/m, "")).replace(/\s+/g, " "), v: 1 });
      await writeFile(path.join(OUT, "novel", book.slug, `${n}.json`), JSON.stringify({ n, title, volume: vol, words, html: page.html }));
    }
    novels.push({ slug: book.slug, title: toc.title, intro: toc.intro, total: toc.volumes.at(-1).to, words: chapters.reduce((a, c) => a + c.words, 0), volumes: toc.volumes.filter((v) => v.from <= toc.published), chapters });
  }

  // 旁传。完整检查在 kit/check_sidestories.py，这里只守住会伤到页面的几条
  const side = config.sidestories, tales = [];
  if (!/^(https:\/\/\S+)?$/.test(side.repo)) throw new Error("sidestories.repo 要是 https 网址");
  for (const f of (await readdir(abs(side.dir))).filter((n) => /^[^_.].*\.json$/.test(n)).sort()) {
    const file = `${side.dir}/${f}`, c = JSON.parse(await read(file));
    for (const k of ["题名", "作者", "类型", "简介", "网址", "仓库", "年代", "地点", "正史剧透", "AI参与"]) if (typeof c[k] !== "string" || !c[k].trim()) throw new Error(`${file} 缺「${k}」`);
    for (const k of ["网址", "仓库"]) if (new URL(c[k]).protocol !== "https:") throw new Error(`${file}「${k}」要是 https 网址`);
    const id = f.replace(/\.json$/, "");
    tales.push({ id, title: c.题名, author: c.作者, kind: c.类型, intro: c.简介, url: c.网址, repo: c.仓库, era: c.年代, place: c.地点, spoiler: c.正史剧透, ai: c.AI参与, updated: updated(file), lost: side.lost.includes(id) });
  }
  tales.sort((a, b) => (b.updated ?? "").localeCompare(a.updated ?? "") || a.id.localeCompare(b.id));

  // 舆图
  const chart = JSON.parse(await read(config.map.spots)), towns = JSON.parse(await read(config.map.places)).地点;
  const places = towns.filter((t) => chart.点[t.id] && t.知情?.includes("公开")).map((t) => ({ id: t.id, name: t.名, kind: t.类, land: t.归属, people: t.人口_万 ?? 0, alias: Object.entries(t.别称 ?? {}).map(([who, name]) => `${who}叫「${name}」`).join("，"), text: t.说明, x: +(chart.点[t.id][0] / chart.宽 * 100).toFixed(3), y: +(chart.点[t.id][1] / chart.高 * 100).toFixed(3) }));
  const map = { image: await media(config.map.image, "山口两边舆图：孤洲全图、山口与白芦川、天镜湖、十二村"), places };

  const recent = [...index].filter((d) => d.updated).sort((a, b) => b.updated.localeCompare(a.updated)).slice(0, 6);
  const site = { official: config.official, map, scope: PUBLIC_ONLY ? "public" : "all", built: new Date().toISOString().slice(0, 10), sections: config.sections, docs: index, galleries, figures, peoples, novels, sidestories: { repo: side.repo, items: tales }, scale: await media(posix.join(p.dir, p.scale), "十二人按同一把尺并排，从一米三八的羽族女子到两米九的角族男子"), recent };
  await writeFile(path.join(OUT, "site.json"), JSON.stringify(site));
  await writeFile(path.join(SITE, "public/search.json"), JSON.stringify(search));
  for (const f of await readdir(MEDIA)) if (!kept.has(f)) await rm(path.join(MEDIA, f));
  let bytes = 0;
  for (const f of kept) bytes += (await stat(path.join(MEDIA, f))).size;
  console.log(`文字 ${index.length} 篇，小说 ${novels.map((b) => `《${b.title}》${b.chapters.length} 章 ${b.words} 字`).join("、")}，画 ${galleries.reduce((n, g) => n + g.items.length, 0)} 幅，图解 ${figures.length} 幅，人物图 ${peoples.length * 8} 张，旁传 ${tales.length} 部。媒体 ${kept.size} 件，${(bytes / 1e6).toFixed(0)} MB。范围：${site.scope}`);
}
await main();
