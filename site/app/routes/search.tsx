import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { useSpoilers } from "~/lib/prefs";
import { page } from "~/lib/meta";

type Block = { s: string; t: string; i: string; h: string; x: string; v?: 1 };
export const meta = () => page("查找", "查遍全部文字。");

export default function Search() {
  const [params, setParams] = useSearchParams();
  const [blocks, setBlocks] = useState<Block[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [text, setText] = useState("");
  // 页面是预先生成的，地址里的词要等到浏览器里才读
  useEffect(() => { setText(params.get("q") ?? ""); }, [params]);
  useEffect(() => { fetch("/search.json").then((r) => r.json()).then(setBlocks, () => setFailed(true)); }, []);
  const [shown, setShown] = useSpoilers();
  const words = useMemo(() => text.trim().toLowerCase().split(/\s+/).filter(Boolean), [text]);
  const found = useMemo(() => (!blocks || !words.length ? [] : blocks
    .filter((b) => { const all = `${b.t}${b.h}${b.x}`.toLowerCase(); return words.every((w) => all.includes(w)); })
    .sort((a, b) => Number(b.h.toLowerCase().includes(words[0])) - Number(a.h.toLowerCase().includes(words[0])))), [blocks, words]);
  const hits = shown ? found : found.filter((b) => !b.v), hidden = found.length - hits.length;
  return (
    <div className="wrap page search">
      <h1>查找</h1>
      <form className="ask" role="search" onSubmit={(e) => { e.preventDefault(); setParams(text ? { q: text } : {}, { replace: true, preventScrollReset: true }); }}>
        <input type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="人名、地名、一句话" aria-label="查找全书" autoFocus /><button>查找</button>
      </form>
      <p className="count" aria-live="polite">{failed ? "索引没能载入，刷新再试。" : !words.length ? "多个词用空格隔开。" : !blocks ? "正在翻书" : hits.length ? `${hits.length} 处${hits.length > 80 ? "，先列前 80 处" : ""}` : hidden ? "不剧透的篇目里没有。" : "没有找到。换个短一点的词试试。"}</p>
      {hidden > 0 && <p className="more"><button type="button" className="textlink" onClick={() => setShown(true)}>另有 {hidden} 处在小说和会剧透的篇目里，也列出来</button></p>}
      <ol className="hits">{hits.slice(0, 80).map((b) => <li key={b.s + b.i}><Link to={`${b.s.startsWith("novel/") ? "/" : "/library/"}${b.s}${b.i ? `#${b.i}` : ""}`}><strong>{b.t}{b.h && `　${b.h}`}</strong><span><Snippet text={b.x} words={words} /></span></Link></li>)}</ol>
    </div>
  );
}

function Snippet({ text, words }: { text: string; words: string[] }) {
  const at = Math.max(0, text.toLowerCase().indexOf(words[0]) - 28);
  const piece = (at ? "……" : "") + text.slice(at, at + 130).replace(/\n/g, " ");
  const pattern = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return piece.split(pattern).map((s, i) => (i % 2 ? <mark key={i}>{s}</mark> : s));
}
