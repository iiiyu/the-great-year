import { Link } from "react-router";
import type { Route } from "./+types/peoples";
import { Picture, useZoom } from "~/components/ui";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => ({ peoples: site.peoples, scale: site.scale });
export const meta = ({ loaderData }: Route.MetaArgs) => page("六族", "人族与妖族五支。各自在一种地方活下来，身体也各照那个地方长。", loaderData?.scale.src);

export default function Peoples({ loaderData: d }: Route.ComponentProps) {
  const zoom = useZoom();
  return (
    <div className="wrap page">
      <h1>六族</h1>
      <p className="intro">山隆起以后，南北隔了几百万年。北方只有人族一支，南方五支各在一种地方活下来，身体也各照那个地方长。他们不是人添了角和鳞。</p>
      <button className="mount scale" onClick={() => zoom(d.scale)} aria-label="看大图：十二人同尺"><Picture image={d.scale} sizes="(min-width: 80rem) 76rem, 220vw" eager /></button>
      <ul className="races">
        {d.peoples.map((p) => (
          <li key={p.slug}><Link to={`/peoples/${p.slug}`} prefetch="intent">
            <div className="pair">{p.people.map((x) => <span key={x.sex}><Picture image={x.views[0].image} sizes="(min-width: 60rem) 50vw, 92vw" /></span>)}</div>
            <h2>{p.name}</h2><span className="home">{p.home}</span><p>{p.line}</p>
          </Link></li>
        ))}
      </ul>
      <p className="more"><Link to="/library/yao-forms">妖族形体：每一处是做什么用的</Link><Link to="/library/language">语言与交流：六张嘴怎样谈成一桩买卖</Link><Link to="/library/daily-life">族群与生活：吃什么，住哪里，怎么骂人</Link></p>
    </div>
  );
}
