import { useRef } from "react";
import { Link } from "react-router";
import type { Route } from "./+types/chapter";
import { useMark } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { find, loadChapter, site } from "~/lib/site.server";

export async function loader({ params }: Route.LoaderArgs) {
  const { slug, title, total, chapters: list } = find(site.novels, params.book);
  const chapter = await loadChapter(slug, params.n);
  return { book: { slug, title, total }, chapter, prev: list.find((c) => c.n === chapter.n - 1) ?? null, next: list.find((c) => c.n === chapter.n + 1) ?? null };
}
export const meta = ({ loaderData: d }: Route.MetaArgs) => (d ? page(`第 ${d.chapter.n} 章　${d.chapter.title}`, `《${d.book.title}》卷${d.chapter.volume.n}，${d.chapter.volume.name}`) : []);

export default function ChapterPage({ loaderData: { book, chapter: c, prev, next } }: Route.ComponentProps) {
  const prose = useRef<HTMLDivElement>(null), back = useMark(book.slug, c.n, c.title, prose);
  const home = `/novel/${book.slug}`;
  return (
    <article className="chapter">
      <header><Link to={home}>{book.title}　{c.volume.name}</Link><h1><small>第 {c.n} 章</small>{c.title}</h1>{back && <button type="button" className="back" onClick={back}>回到上次读到的地方</button>}</header>
      <div className="prose" ref={prose} dangerouslySetInnerHTML={{ __html: c.html }} />
      <nav className="turn" aria-label="前后各章">
        {prev ? <Link to={`${home}/${prev.n}`} rel="prev">上一章<strong>{prev.title}</strong></Link> : <span />}
        {next ? <Link to={`${home}/${next.n}`} rel="next">下一章<strong>{next.title}</strong></Link> : <Link to={home}>目录<strong>{c.n < book.total ? "后面还在写" : "全书完"}</strong></Link>}
      </nav>
    </article>
  );
}
