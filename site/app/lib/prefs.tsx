import { useEffect, useState } from "react";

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

export function useMark(book: string, n: number, title: string) {
  useEffect(() => write(`read:${book}`, JSON.stringify({ n, title })), [book, n, title]);
}
export function useLastRead(book: string) {
  const [last, setLast] = useState<{ n: number; title: string } | null>(null);
  useEffect(() => { try { const v = JSON.parse(read(`read:${book}`)); if (Number.isInteger(v?.n)) setLast(v); } catch { /* 没读过 */ } }, [book]);
  return last;
}
