import { isRouteErrorResponse, Link, Links, Meta, NavLink, Outlet, Scripts, ScrollRestoration, useLocation } from "react-router";
import type { Route } from "./+types/root";
import { ZoomProvider } from "~/components/ui";
import { origin } from "~/lib/meta";
import { early, Prefs } from "~/lib/prefs";
import { site } from "~/lib/site.server";
import "@fontsource-variable/noto-serif-sc";
import "./app.css";

export const links: Route.LinksFunction = () => [{ rel: "icon", href: "/favicon.svg", type: "image/svg+xml" }];

const nav = [["/novel", "小说"], ["/map", "地图"], ["/gallery", "画集"], ["/peoples", "六族"], ["/library", "书房"], ["/sidestories", "旁传"], ["/search", "查找"]];

export function Layout({ children }: { children: React.ReactNode }) {
  const here = origin && origin + useLocation().pathname.replace(/(.)\/$/, "$1");
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#22312f" />
        <script dangerouslySetInnerHTML={{ __html: early }} />
        <Meta />
        <Links />
        {here && <><link rel="canonical" href={here} /><meta property="og:url" content={here} /></>}
      </head>
      <body>
        <a className="skip" href="#main">跳到正文</a>
        <header className="bar">
          <Link to="/" className="brand">大椿</Link>
          <nav aria-label="全站">{nav.map(([to, name]) => <NavLink key={to} to={to} prefetch="intent">{name}</NavLink>)}</nav>
        </header>
        {children}
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export const loader = () => ({ official: site.official });

export default function App({ loaderData }: Route.ComponentProps) {
  return (
      <ZoomProvider>
        <main id="main"><Outlet /></main>
        <footer className="foot">
          <p>「上古有大椿者，以八千岁为春，八千岁为秋。」这个世界的旱涝与迁徙，也推在一轮漫长的天时上。</p>
          <p><Link to="/library">书房</Link><Link to="/figures">图解</Link><Link to="/works">各部作品</Link><Link to="/sidestories">旁传</Link><Link to="/search">查找</Link></p>
          <Prefs />
          {!loaderData.official && <p className="unofficial">《大椿》旁传，非官方作品。</p>}
        </footer>
      </ZoomProvider>
  );
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  const lost = isRouteErrorResponse(error) && error.status === 404;
  return (
    <main id="main" className="wrap lost">
      <title>{lost ? "没有这一页 · 大椿" : "页面出错 · 大椿"}</title>
      <h1>{lost ? "这里没有路" : "这一页没能打开"}</h1>
      <p>{lost ? "地址也许改过。从书房的目录里找，或者直接查一个词。" : "刷新一次再试。若还是打不开，先从首页走。"}</p>
      <p className="ways"><Link to="/library">去书房</Link><Link to="/search">查找</Link><Link to="/">回首页</Link></p>
      {import.meta.env.DEV && error instanceof Error && <pre>{error.stack}</pre>}
    </main>
  );
}
