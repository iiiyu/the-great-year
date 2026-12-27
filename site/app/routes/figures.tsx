import { Link } from "react-router";
import type { Route } from "./+types/figures";
import { Picture, useZoom } from "~/components/ui";
import { Veil } from "~/lib/prefs";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => ({ figures: site.figures });
export const meta = () => page("图解", "长城的剖面、一块砖的一百五十天、三千年长轴、银两与米价。每幅图都有同样内容的文字。");

export default function Figures({ loaderData }: Route.ComponentProps) {
  const zoom = useZoom();
  const groups = [...new Set(loaderData.figures.map((f) => f.group))];
  return (
    <div className="wrap page">
      <h1>图解</h1>
      <p className="intro">点图放大。每幅另有同样内容的数表和说明，看不清图，读字也够。</p>
      {groups.map((g) => {
        const list = loaderData.figures.filter((f) => f.group === g);
        return (
          <section key={g} className="figures">
            <h2>{g === "早先七幅图解" ? "天地与长城" : g}</h2>
            <Veil why={list[0].backstage ? "是裁定推演用的数，书里的人至多知道一部分。" : ""}><ul>{list.map((f) => (
              <li key={f.n}>
                <button onClick={() => zoom(f.image)} aria-label={`看大图：${f.title}`}><Picture image={f.image} sizes="33vw" /></button>
                <h3>{f.title}</h3><Link to={f.to}>数表与说明</Link>
              </li>))}</ul></Veil>
          </section>
        );
      })}
    </div>
  );
}
