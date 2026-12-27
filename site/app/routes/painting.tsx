import { useEffect } from "react";
import { Link, useNavigate } from "react-router";
import type { Route } from "./+types/painting";
import { Picture, useZoom } from "~/components/ui";
import { page } from "~/lib/meta";
import { Veil } from "~/lib/prefs";
import { find, site } from "~/lib/site.server";

export function loader({ params }: Route.LoaderArgs) {
  const g = find(site.galleries, params.set), n = Number(params.n), item = g.items[n - 1];
  if (!item) throw new Response("没有这一幅", { status: 404 });
  return { set: g.slug, setTitle: g.title, spoils: g.spoils, n, total: g.items.length, item, prev: g.items[n - 2]?.title, next: g.items[n]?.title };
}
export const meta = ({ loaderData: d }: Route.MetaArgs) => (d ? page(d.item.title, d.item.text || d.setTitle, d.item.image.src) : []);

export default function PaintingPage({ loaderData: d }: Route.ComponentProps) {
  const navigate = useNavigate(), zoom = useZoom(), base = `/gallery/${d.set}`;
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || document.querySelector("dialog[open]") || (e.target as HTMLElement).matches("input")) return;
      if (e.key === "ArrowLeft" && d.prev) navigate(`${base}/${d.n - 1}`);
      if (e.key === "ArrowRight" && d.next) navigate(`${base}/${d.n + 1}`);
    };
    addEventListener("keydown", key);
    return () => removeEventListener("keydown", key);
  }, [d, base, navigate]);
  return (
    <Veil key={d.set} why={d.spoils}><article className="painting">
      <button className="canvas" onClick={() => zoom(d.item.image)} aria-label={`看大图：${d.item.title}`}><Picture key={d.item.image.src} image={d.item.image} sizes="100vw" eager /></button>
      <div className="placard">
        <div><Link to={base} className="back">{d.setTitle}</Link><h1>{d.item.title}</h1>{d.item.place && <p className="place">{d.item.place}</p>}</div>
        <div>
          {d.item.text && <p className="caption">{d.item.text}</p>}
          {d.item.scene && <p className="scene">{d.item.scene}</p>}
          {d.item.refs.length > 0 && <p className="refs">出处：{d.item.refs.map((r) => <Link key={r.to} to={r.to}>{r.title}</Link>)}</p>}
        </div>
        <nav aria-label="前后各幅">
          {d.prev ? <Link to={`${base}/${d.n - 1}`} prefetch="render" rel="prev">上一幅<strong>{d.prev}</strong></Link> : <span />}
          {d.next ? <Link to={`${base}/${d.n + 1}`} prefetch="render" rel="next">下一幅<strong>{d.next}</strong></Link> : <span />}
        </nav>
      </div>
    </article></Veil>
  );
}
