import data from "~/generated/site.json";
import type { Chapter, Doc, Site } from "./types";

export const site = data as unknown as Site;

const docs = import.meta.glob<Doc>("../generated/docs/*.json", { import: "default" });
export async function loadDoc(slug: string) {
  const load = docs[`../generated/docs/${slug}.json`];
  if (!load) throw new Response("没有这一篇", { status: 404 });
  return load();
}
const chapters = import.meta.glob<Chapter>("../generated/novel/*/*.json", { import: "default" });
export async function loadChapter(book: string, n: string) {
  const load = chapters[`../generated/novel/${book}/${n}.json`];
  if (!load) throw new Response("这一章还没有写到", { status: 404 });
  return load();
}
export function find<T extends { slug: string }>(list: T[], slug: string): T {
  const item = list.find((x) => x.slug === slug);
  if (!item) throw new Response("没有这一页", { status: 404 });
  return item;
}
