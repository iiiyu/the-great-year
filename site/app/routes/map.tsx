import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import type { Route } from "./+types/map";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => site.map;
export const meta = () => page("地图", "从极北冰原到南方大荒。点一处地方，看它叫什么，住着什么人。");

export default function MapPage({ loaderData: { image, places } }: Route.ComponentProps) {
  const [id, setId] = useState("zhong-cheng");
  const card = useRef<HTMLDivElement>(null);
  const place = places.find((p) => p.id === id)!;
  const lands = [...new Set(places.map((p) => p.land))];
  useEffect(() => { const from = location.hash.slice(1); if (places.some((p) => p.id === from)) setId(from); }, [places]);
  const pick = (next: string) => { setId(next); history.replaceState(history.state, "", `#${next}`); };
  return (
    <div className="wrap page">
      <h1>地图</h1>
      <p className="intro">左边是整片孤洲，右边把山口、天镜湖和十二村放大。点一处地方，看那里的人怎样过日子。</p>
      <div className="atlas">
        <div className="sheet" tabIndex={0} role="region" aria-label="舆图，可以左右滚动">
          <div>
            <img src={image.src} width={image.width} height={image.height} alt={image.alt} />
            {places.map((p) => <button key={p.id} type="button" title={p.name} aria-label={p.name} aria-pressed={p.id === id} style={{ left: `${p.x}%`, top: `${p.y}%` }} onClick={() => pick(p.id)} />)}
          </div>
        </div>
        <div className="spot" ref={card} aria-live="polite">
          <h2>{place.name}</h2>
          <p className="facts">{place.kind}，{place.land}{place.people > 0 && `，约 ${place.people >= 1 ? `${place.people} 万` : Math.round(place.people * 10000).toLocaleString("zh-CN")} 人`}</p>
          {place.alias && <p className="facts">{place.alias}</p>}
          <p>{place.text}</p>
          <Link to={`/search?q=${encodeURIComponent(place.name)}`}>查书里哪些地方提到它</Link>
        </div>
      </div>
      <section className="gazetteer">
        <h2>全部地名</h2>
        {lands.map((l) => <div key={l}><h3>{l}</h3><p>{places.filter((p) => p.land === l).map((p) => <button key={p.id} type="button" aria-pressed={p.id === id} onClick={() => { pick(p.id); card.current?.scrollIntoView({ block: "center" }); }}>{p.name}</button>)}</p></div>)}
      </section>
    </div>
  );
}
