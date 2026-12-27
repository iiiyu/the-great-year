import { Link } from "react-router";
import type { Route } from "./+types/gallery";
import { Picture } from "~/components/ui";
import { Veil } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => ({ galleries: site.galleries });
export const meta = () => page("画集", "水墨十景、沙盘场景与设定片剧照。");

export default function Gallery({ loaderData }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <h1>画集</h1>
      {loaderData.galleries.map((g) => (
        <section key={g.slug} className="set">
          <div className="head"><h2><Link to={`/gallery/${g.slug}`}>{g.title}</Link></h2><p>{g.intro}</p><Link to={`/gallery/${g.slug}`}>全部 {g.items.length} 幅</Link></div>
          <Veil why={g.spoils}><div className="preview">{g.items.slice(0, 5).map((p, i) => <Link key={p.title} to={`/gallery/${g.slug}/${i + 1}`}><Picture image={p.image} sizes={i ? "25vw" : "50vw"} /><span>{p.title}</span></Link>)}</div></Veil>
        </section>
      ))}
    </div>
  );
}
