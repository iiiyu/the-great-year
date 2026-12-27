import { Link } from "react-router";
import type { Route } from "./+types/novel";
import { page } from "~/lib/meta";
import { site } from "~/lib/site.server";

export const loader = () => site.novels.map(({ slug, title, intro, total, words, chapters }) => ({ slug, title, intro, total, words, done: chapters.length }));
export const meta = () => page("小说", "同一个世界里的长篇。");

export default function NovelsPage({ loaderData: books }: Route.ComponentProps) {
  return (
    <div className="wrap page">
      <h1>小说</h1>
      <p className="intro">同一道长城，各讲各的人。先读哪一部都行。</p>
      <ul className="works">{books.map((b) => (
        <li key={b.slug}>
          <h2>《{b.title}》</h2>
          <span>{b.done < b.total ? `已写 ${b.done} 章，全书 ${b.total} 章` : `${b.total} 章，已写完`}，{b.words.toLocaleString("zh-CN")} 字</span>
          <p>{b.intro}</p>
          <Link to={`/novel/${b.slug}`} prefetch="intent">看目录</Link>
        </li>
      ))}</ul>
    </div>
  );
}
