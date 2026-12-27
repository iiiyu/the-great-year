import { Link } from "react-router";
import type { Route } from "./+types/works";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

// 上面写死的两部以外，自己目录里新起的作品也列出来
export const loader = () => site.novels.filter((b) => b.slug !== "gate" && b.slug !== "answer").map((b) => ({ name: `《${b.title}》`, kind: "小说", state: `${b.chapters.length} 章`, text: b.intro, to: `/novel/${b.slug}`, link: "看目录" }));
export const meta = () => page("各部作品", "同一个世界里的小说、画、短片与推演。");
const works = [
  { name: "《山口两边》", kind: "画集与短片", state: "第一辑十幅，设定片第一版", text: "从两族初遇画到东海寻亲铺。短片十二镜，没有旁白。", to: "/gallery/two-sides", link: "看十景" },
  { name: "《城没有门》", kind: "长篇小说", state: "二百零四章，已写完", text: "二十岁那年他站在船头，替六十条船作了保，只保回来十条。", to: "/novel/gate", link: "从第一章读起" },
  { name: "《应一声》", kind: "长篇小说", state: "四百五十章，已写完", text: "长城脚底下有一座寨子，夜里谁叫门都不开。守门的是个角族人，她下坎来找她哥哥。", to: "/novel/answer", link: "从第一章读起" },
  { name: "世界沙盘", kind: "推演", state: "资料齐备，可以开跑", text: "从萧凡出生前三十年开始，每个人只凭自己知道的事作决定。", to: "/library/sandbox", link: "看沙盘资料" },
];
export default function Works({ loaderData }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <h1>各部作品</h1>
      <p className="intro">共用一个世界，各讲各的人。</p>
      <ul className="works">{[...loaderData, ...works].map((w) => <li key={w.name}><h2>{w.name}</h2><span>{w.kind}，{w.state}</span><p>{w.text}</p><Link to={w.to}>{w.link}</Link></li>)}</ul>
      <p className="ways"><Link to="/sidestories">别人写的，看旁传</Link></p>
    </div>
  );
}
