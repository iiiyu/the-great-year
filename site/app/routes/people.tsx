import { useState } from "react";
import { Link } from "react-router";
import type { Route } from "./+types/people";
import { Picture, useZoom } from "~/components/ui";
import { page } from "~/lib/meta";
import { find, site } from "~/lib/site.server";

export const loader = ({ params }: Route.LoaderArgs) => ({ race: find(site.peoples, params.race), all: site.peoples.map(({ slug, name }) => ({ slug, name })) });
export const meta = ({ loaderData: d }: Route.MetaArgs) => (d ? page(d.race.name, d.race.line, d.race.people[0].views[0].image.src) : []);

export default function PeoplePage({ loaderData: { race, all } }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <nav className="siblings" aria-label="六族">{all.map((r) => <Link key={r.slug} to={`/peoples/${r.slug}`} aria-current={r.slug === race.slug ? "page" : undefined}>{r.name}</Link>)}</nav>
      <h1>{race.name}</h1>
      <p className="intro">{race.line}<br />{race.home}。</p>
      {race.people.map((p) => <Person key={race.slug + p.sex} race={race.name} person={p} />)}
      <p className="more"><Link to={`/library/${race.folk}`}>{race.name}怎样过一生</Link><Link to={`/library/${race.doc}`}>{race.name}造型全文：尺寸、衣着、配色</Link>{race.slug !== "ren" && <Link to={`/library/yao-forms#${race.name}`}>为什么长成这样</Link>}</p>
    </div>
  );
}

function Person({ race, person }: { race: string; person: Route.ComponentProps["loaderData"]["race"]["people"][number] }) {
  const [view, setView] = useState(0);
  const zoom = useZoom(), v = person.views[view];
  return (
    <section className="person">
      <div className="who"><h2>{race}{person.sex}子</h2><span>{person.height.toFixed(2)} 米</span><p>{person.note}</p></div>
      <div className="tabs" role="group" aria-label="换版式">{person.views.map((x, i) => <button key={x.id} aria-pressed={i === view} onClick={() => setView(i)}>{x.title}</button>)}</div>
      <button className="mount" onClick={() => zoom(v.image)} aria-label={`看大图：${v.image.alt}`}><Picture key={v.id} image={v.image} sizes="(min-width: 80rem) 76rem, 94vw" /></button>
    </section>
  );
}
