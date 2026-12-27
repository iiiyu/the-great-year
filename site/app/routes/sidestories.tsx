import { useState } from "react";
import type { Route } from "./+types/sidestories";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";
import type { Sidestory } from "~/lib/types";

export const loader = () => site.sidestories;
export const meta = () => page("旁传", "别人从《大椿》领走一个世界，写出来的作品。");

const out = { target: "_blank", rel: "nofollow ugc noreferrer" };

function Tale({ t }: { t: Sidestory }) {
  return (
    <li>
      <h2>{t.title}</h2>
      <span>{t.kind}，{t.author} 作</span>
      {t.spoiler === "重" ? <details><summary>简介会说破正史的结局，点开再看</summary><p>{t.intro}</p></details> : <p>{t.intro}</p>}
      <p className="facts">{t.era}，{t.place}。正史剧透：{t.spoiler}。AI 参与：{t.ai}</p>
      <div className="go">{t.lost ? <span>作品页暂时打不开</span> : <a href={t.url} {...out}>去作者的网站</a>}<a href={t.repo} {...out}>看仓库</a></div>
    </li>
  );
}

export default function Sidestories({ loaderData: { repo, items } }: Route.ComponentProps) {
  const [kind, setKind] = useState("");
  const kinds = [...new Set(items.map((t) => t.kind))];
  return (
    <div className="wrap page">
      <h1>旁传</h1>
      <p className="intro">别人从这里领走一个世界，写出来的作品。作品都在作者自己的网站上，这里只记名字和去处。</p>

      {kinds.length > 1 && <div className="kinds" role="group" aria-label="按类型看">{["", ...kinds].map((k) => <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>{k || "全部"}</button>)}</div>}
      {items.length > 0 && <ul className="works tales">{items.filter((t) => !kind || t.kind === kind).map((t) => <Tale key={t.id} t={t} />)}</ul>}

      <section className="join">
        {items.length === 0 && <><h2>还没有人登记</h2><p>第一部旁传会写在这里。</p></>}
        <h2>领走一个世界，写你自己的</h2>
        <ol>
          <li>在 GitHub 上 Fork 主仓库，整个世界的设定都在里面。</li>
          <li>用你惯用的 AI 工具打开它，费用走你自己的账号。不用 AI，自己动手写也一样。</li>
          <li>写成以后放到你自己的网站，注明「《大椿》旁传，非官方作品」。</li>
          <li>回主仓库交一张登记卡，写上题名、简介和网址。收进来以后，网站下次发布时就会列在这一页。</li>
        </ol>
        <p className="ways">{repo ? <a href={`${repo}/blob/main/CONTRIBUTING.md`} {...out}>看完整的参与指南</a> : "主仓库还没有公开，登记尚未开放。"}</p>
        <h2>旁传和正史</h2>
        <p>旁传可以跟正史冲突，也可以互相冲突。登记不评好坏，不等于推荐，也不算进正史。</p>
        <p>作品归各自的作者，内容也由作者自己负责。</p>
      </section>
    </div>
  );
}
