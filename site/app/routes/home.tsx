import { Link } from "react-router";
import type { Route } from "./+types/home";
import { Picture } from "~/components/ui";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export function loader() {
  const scroll = site.galleries.find((g) => g.slug === "two-sides")!;
  const map = site.figures.filter((f) => [1, 2, 5].includes(f.n));
  return { map: site.map.image, scroll, scale: site.scale, peoples: site.peoples.map(({ slug, name, line }) => ({ slug, name, line })), figures: map, recent: site.recent, docs: site.docs.length, figureCount: site.figures.length };
}
export const meta = ({ loaderData }: Route.MetaArgs) => page("大椿", "两块陆地相撞，隆起的合山隔出两个天下。这里收着这个世界的画、人物、历史和数目。", loaderData?.scroll.items[0].image.src);

const ways = [
  { title: "一颗星球，三千年", steps: [["land", "雨季与天镜湖"], ["chronicle", "白芦之约与三城往事"], ["two-peoples", "两族与日常"], ["politics", "眼下的选择"]] },
  { title: "一块砖，一个家族", steps: [["great-wall", "刻字的代价"], ["masonry", "营造与利益"], ["xiao-case", "萧家案"], ["xiao", "萧凡的一生"]] },
  { title: "走进别人的人生", steps: [["portraits", "人物群像"], ["threads", "可以单独讲的故事"], ["xiao-scenes", "场景与对白"]] },
];

export default function Home({ loaderData: d }: Route.ComponentProps) {
  const [first, ...rest] = d.scroll.items;
  return (
    <>
      <section className="hero">
        <Picture image={first.image} sizes="100vw" eager />
        <h1>山口两边</h1>
        <div className="hero-text">
          <p>两块陆地相撞，隆起的合山隔出两个天下。后来有人找到一处低平的山口，再后来，山口有了一道墙。</p>
        </div>
      </section>

      <section className="opening wrap">
        <p>白芦川收完最后一季稻，有些人家还会拆开一段篱笆。长城已经立了七百多年，田埂上的孩子没有听过牛铃。</p>
        <p>北方人南逃避洪，南方人北上避旱。两边都把白芦川叫作故乡。无门长城横在他们中间，城上每一块砖里，都留着一位剑仙的修为。</p>
      </section>

      <section className="wrap" aria-labelledby="map-title">
        <div className="head"><h2 id="map-title">从地图进去</h2><p>点一处地方，看它叫什么，住着什么人。</p><Link to="/map">打开地图</Link></div>
        <Link to="/map" className="mount mapdoor" aria-label="打开地图"><Picture image={d.map} sizes="100vw" /></Link>
      </section>

      <section className="scroll" aria-labelledby="scroll-title">
        <div className="wrap head"><h2 id="scroll-title">十景长卷</h2><p>从初见到寻亲，往右展开。</p><Link to="/gallery/two-sides">逐幅细看</Link></div>
        <div className="handscroll" tabIndex={0} role="region" aria-label="十景长卷，可左右滚动">
          {rest.map((p, i) => (
            <Link key={p.title} to={`/gallery/two-sides/${i + 2}`} className="panel">
              <div className="label"><h3>{p.title}</h3><span>{p.place}</span></div>
              <Picture image={p.image} sizes="(min-width: 60rem) 60rem, 90vw" />
            </Link>
          ))}
        </div>
      </section>

      <section className="wrap" aria-labelledby="six">
        <div className="head"><h2 id="six">六族同尺</h2><p>最高的比最矮的高出一米半。他们坐在同一张桌边吃年夜饭。</p></div>
        <Link to="/peoples" className="mount scale"><Picture image={d.scale} sizes="(min-width: 80rem) 76rem, 220vw" /></Link>
        <ul className="six">{d.peoples.map((p) => <li key={p.slug}><Link to={`/peoples/${p.slug}`}><strong>{p.name}</strong><span>{p.line}</span></Link></li>)}</ul>
      </section>

      <section className="ledger">
        <div className="wrap">
          <div className="head"><h2>数目对得上</h2><p>一块砖要一百五十天，一趟路要走几日，一斗米卖多少钱。这个世界的账是真算过的。</p><Link to="/figures">全部 {d.figureCount} 幅图解</Link></div>
          <div className="trio">{d.figures.map((f) => <Link key={f.n} to={f.to}><span className="thumb"><Picture image={f.image} sizes="30vw" /></span><strong>{f.title}</strong></Link>)}</div>
        </div>
      </section>

      <section className="wrap ways-in">
        <div className="head"><h2>从哪里读起</h2><p>书房里有 {d.docs} 篇。三条路，各走各的。</p><Link to="/library">进书房</Link></div>
        <div className="routes">
          {ways.map((w) => <div key={w.title}><h3>{w.title}</h3><ol>{w.steps.map(([slug, name]) => <li key={slug}><Link to={`/library/${slug}`}>{name}</Link></li>)}</ol></div>)}
        </div>
        {d.recent.length > 0 && <><h3 className="recent-title">最近改过</h3><ul className="recent">{d.recent.map((r) => <li key={r.slug}><Link to={`/library/${r.slug}`}>{r.title}</Link><time>{r.updated}</time></li>)}</ul></>}
      </section>
    </>
  );
}
