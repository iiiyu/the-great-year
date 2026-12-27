import { Link, redirect } from "react-router";
import type { Route } from "./+types/book";
import { resumeTo, useLastRead } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { find, site } from "~/lib/site.server";

export function loader({ params }: Route.LoaderArgs) {
  // 只有一部小说时，网址是 /novel/12
  if (/^\d+$/.test(params.book)) throw redirect(`/novel/gate/${params.book}`, 301);
  return find(site.novels, params.book);
}
export const meta = ({ loaderData: d }: Route.MetaArgs) => (d ? page(`《${d.title}》`, d.intro) : []);

export default function BookPage({ loaderData: book }: Route.ComponentProps) {
  const done = book.chapters.length, last = useLastRead(book.slug);
  return (
    <div className="wrap page novel">
      <h1>{book.title}</h1>
      <p className="intro">{book.intro}</p>
      <p className="count">{done < book.total ? `已写 ${done} 章，全书 ${book.total} 章` : `${done} 章，已写完`}，{book.words.toLocaleString("zh-CN")} 字。</p>
      <p className="ways">{last && <Link to={resumeTo(book.slug, last)}>接着读第 {last.n} 章　{last.title}</Link>}<Link to={`/novel/${book.slug}/1`}>从第一章读起</Link></p>
      {book.volumes.map((v) => (
        <section key={v.n}>
          <h2><small>卷{"一二三四五六七八九十".at(v.n - 1) ?? "十一"}</small>{v.name}</h2>
          <ol>{book.chapters.filter((c) => c.volume === v.n).map((c) => <li key={c.n}><Link to={`/novel/${book.slug}/${c.n}`} prefetch="intent"><span>{c.n}</span>{c.title}{last?.n === c.n && <em>读到这里</em>}</Link></li>)}</ol>
        </section>
      ))}
    </div>
  );
}
