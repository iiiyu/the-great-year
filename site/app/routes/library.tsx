import { Link } from "react-router";
import type { Route } from "./+types/library";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => ({ sections: site.sections, docs: site.docs });
export const meta = () => page("书房", "天地、历史、修行、六族与萧家的全部文字。");

export default function Library({ loaderData: d }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <h1>书房</h1>
      <form action="/search" className="ask" role="search"><input name="q" type="search" placeholder="查一个词，比如 牛铃" aria-label="查找全书" /><button>查找</button></form>
      {d.sections.map((s) => (
        <section key={s.id} className="shelf">
          <div><h2>{s.title}</h2><p>{s.note}</p></div>
          <ul>{d.docs.filter((x) => x.section === s.id).map((x) => (
            <li key={x.slug}><Link to={`/library/${x.slug}`} prefetch="intent"><strong>{x.title}{x.spoils && <em>{x.backstage ? "幕后" : "剧透"}</em>}</strong><span>{x.spoils ? `这一篇${x.spoils}` : x.lead}</span></Link></li>))}</ul>
        </section>
      ))}
    </div>
  );
}
