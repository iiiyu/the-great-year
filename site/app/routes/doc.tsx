import { Link, useNavigate } from "react-router";
import type { Route } from "./+types/doc";
import { useZoom } from "~/components/ui";
import { Veil } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { loadDoc, site } from "~/lib/site.server";

export async function loader({ params }: Route.LoaderArgs) {
  const doc = await loadDoc(params.slug);
  return { doc, section: site.sections.find((s) => s.id === doc.section)!.title, shelf: site.docs.filter((d) => d.section === doc.section).map(({ slug, title }) => ({ slug, title })) };
}
export const meta = ({ loaderData: d }: Route.MetaArgs) => (d ? page(d.doc.title, d.doc.lead) : []);

export default function DocPage({ loaderData: { doc, section, shelf } }: Route.ComponentProps) {
  const navigate = useNavigate(), zoom = useZoom();
  // 正文是预先编好的 HTML，站内链接交给路由，图点开看大图
  const click = (e: React.MouseEvent<HTMLElement>) => {
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const target = e.target as HTMLElement;
    if (target instanceof HTMLImageElement) { e.preventDefault(); return zoom({ src: target.src, alt: target.alt }); }
    const link = target.closest("a"), href = link?.getAttribute("href");
    if (!href || link!.target) return;
    if (href.startsWith("/media/")) { e.preventDefault(); return zoom({ src: href, alt: link!.textContent ?? "" }); }
    if (href.startsWith("/")) { e.preventDefault(); navigate(href); }
  };
  const Toc = () => <ul>{doc.toc.map((t) => <li key={t.id} data-level={t.level}><a href={`#${t.id}`}>{t.text}</a></li>)}</ul>;
  return (
    <div className="reader">
      <aside>
        <Link to="/library" className="back">{section}</Link>
        <nav aria-label="同架各篇"><ul>{shelf.map((s) => <li key={s.slug}><Link to={`/library/${s.slug}`} aria-current={s.slug === doc.slug ? "page" : undefined}>{s.title}</Link></li>)}</ul></nav>
      </aside>
      <article>
        <header><h1>{doc.title}</h1><p>{doc.words.toLocaleString("zh-CN")} 字{doc.updated && `，${doc.updated} 改过`}</p></header>
        <Veil key={doc.slug} why={doc.spoils}>
        {doc.toc.length > 2 && <details className="toc-inline"><summary>本篇目录</summary><Toc /></details>}
        <div className="prose" onClick={click} dangerouslySetInnerHTML={{ __html: doc.html }} />
        </Veil>
        <nav className="turn" aria-label="前后各篇">
          {doc.prev ? <Link to={`/library/${doc.prev.slug}`} rel="prev">上一篇<strong>{doc.prev.title}</strong></Link> : <span />}
          {doc.next ? <Link to={`/library/${doc.next.slug}`} rel="next">下一篇<strong>{doc.next.title}</strong></Link> : <span />}
        </nav>
      </article>
      {doc.toc.length > 2 && <nav className="toc" aria-label="本篇目录"><Toc /></nav>}
    </div>
  );
}
