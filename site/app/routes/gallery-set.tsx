import { Link } from "react-router";
import type { Route } from "./+types/gallery-set";
import { Picture } from "~/components/ui";
import { Veil } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { find, site } from "~/lib/site.server";

export const loader = ({ params }: Route.LoaderArgs) => find(site.galleries, params.set);
export const meta = ({ loaderData: g }: Route.MetaArgs) => (g ? page(g.title, g.intro, g.items[0].image.src) : []);

export default function GallerySet({ loaderData: g }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <Link to="/gallery" className="back">画集</Link>
      <h1>{g.title}</h1>
      <p className="intro">{g.intro}</p>
      <Veil key={g.slug} why={g.spoils}><ul className="plates">
        {g.items.map((p, i) => (
          <li key={p.title}><Link to={`/gallery/${g.slug}/${i + 1}`}>
            <Picture image={p.image} sizes="(min-width: 60rem) 50vw, 92vw" eager={i < 2} />
            <h2>{p.title}</h2>{p.place && <span>{p.place}</span>}{p.text && <p>{p.text}</p>}
          </Link></li>
        ))}
      </ul></Veil>
    </div>
  );
}
