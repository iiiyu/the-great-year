import { type RefObject, useEffect, useState } from "react";

// 剧透、明暗、读到哪里，都只记在读者自己的浏览器里
const read = (key: string) => { try { return localStorage.getItem(key) ?? ""; } catch { return ""; } };
const write = (key: string, value: string) => { try { value ? localStorage.setItem(key, value) : localStorage.removeItem(key); } catch { /* 不让存就算了 */ } };
const html = () => document.documentElement;

// 在页面画出来以前跑，免得先闪一下
export const early = `(function(d){d.js="";try{var s=localStorage.getItem("spoilers"),t=localStorage.getItem("theme");if(s)d.spoilers=s;if(t)d.theme=t}catch(e){}})(document.documentElement.dataset)`;

function usePref(key: "spoilers" | "theme") {
  const [value, setValue] = useState("");
  useEffect(() => {
    const sync = () => setValue(html().dataset[key] ?? "");
    sync();
    addEventListener("prefs", sync);
    return () => removeEventListener("prefs", sync);
  }, [key]);
  return [value, (next: string) => {
    if (next) html().dataset[key] = next; else delete html().dataset[key];
    write(key, next);
    dispatchEvent(new Event("prefs"));
  }] as const;
}
export const useSpoilers = () => { const [v, set] = usePref("spoilers"); return [v === "show", (on: boolean) => set(on ? "show" : "")] as const; };

export function Prefs() {
  const [shown, setShown] = useSpoilers(), [theme, setTheme] = usePref("theme");
  return (
    <div className="prefs">
      <button type="button" aria-pressed={shown} onClick={() => setShown(!shown)}>{shown ? "剧透：不拦" : "剧透：先盖着"}</button>
      <label>明暗 <select value={theme} onChange={(e) => setTheme(e.target.value)}><option value="">随系统</option><option value="light">白天</option><option value="dark">夜里</option></select></label>
    </div>
  );
}

// 会剧透的内容先盖着。没有脚本的浏览器直接显示
export function Veil({ why, children }: { why: string; children: React.ReactNode }) {
  const [open, setOpen] = useState(false), [, setShown] = useSpoilers();
  if (!why) return children;
  return (
    <div className={open ? "veil open" : "veil"}>
      <div className="gate">
        <p>这里{why}</p>
        <button type="button" onClick={() => setOpen(true)}>这次看</button>
        <button type="button" onClick={() => { setOpen(true); setShown(true); }}>以后都不拦</button>
      </div>
      <div className="veiled">{children}</div>
    </div>
  );
}

// 书签：每部书记一处。p 是正文第几段，从 0 数起。记段落不记像素，换了屏幕宽窄也对得上
export type Mark = { n: number; title: string; p: number };
const readMark = (book: string): Mark | null => {
  try {
    const v = JSON.parse(read(`read:${book}`));
    return Number.isInteger(v?.n) ? { n: v.n, title: String(v.title ?? ""), p: Number.isInteger(v.p) ? v.p : 0 } : null;
  } catch { return null; }
};
export const resumeTo = (book: string, m: Mark) => `/novel/${book}/${m.n}${m.p > 0 ? "#mark" : ""}`;

export function useLastRead(book: string) {
  const [last, setLast] = useState<Mark | null>(null);
  useEffect(() => setLast(readMark(book)), [book]);
  return last;
}

function goTo(prose: HTMLElement | null, p: number) {
  const el = prose?.children[Math.min(p, prose.children.length - 1)];
  if (!el) return;
  prose!.querySelector(".here")?.classList.remove("here");
  el.classList.add("here");
  el.scrollIntoView({ behavior: "instant" });
}

// 边读边记。网址带 #mark 就直接回到上次那一段；从别处进到同一章，则交回一个「回到那里」的函数，由读者自己点
export function useMark(book: string, n: number, title: string, prose: RefObject<HTMLElement | null>) {
  const [back, setBack] = useState<number | null>(null);
  useEffect(() => {
    const el = prose.current;
    if (!el) return;
    const old = readMark(book), at = old?.n === n ? old.p : 0;
    const save = (p: number) => write(`read:${book}`, JSON.stringify({ n, title, p }));
    save(at);
    const jump = at > 0 && location.hash === "#mark";
    setBack(at > 0 && !jump ? at : null);
    if (jump) goTo(el, at);

    let timer = 0;
    const note = () => {
      clearTimeout(timer); timer = 0;
      // 与 scrollIntoView 停下的位置用同一条线，回来以后再记，还是同一段
      const line = (parseFloat(getComputedStyle(html()).scrollPaddingTop) || 0) + 1;
      const p = [...el.children].findIndex((c) => c.getBoundingClientRect().bottom > line);
      save(p < 0 ? el.children.length - 1 : p);
    };
    const onScroll = () => { timer ||= window.setTimeout(note, 200); };
    const onHide = () => { if (timer) note(); };
    addEventListener("scroll", onScroll, { passive: true });
    addEventListener("pagehide", onHide);
    return () => { clearTimeout(timer); removeEventListener("scroll", onScroll); removeEventListener("pagehide", onHide); };
  }, [book, n, title, prose]);
  return back === null ? null : () => { goTo(prose.current, back); setBack(null); };
}
