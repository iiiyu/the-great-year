// 发布时设 VITE_SITE_ORIGIN=https://你的网址，分享出去才有封面图。不设也能用。
export const origin = (import.meta.env.VITE_SITE_ORIGIN ?? "").replace(/\/$/, "");

export const page = (title: string, description: string, image?: string) => [
  { title: title === "大椿" ? "大椿 · 山口两边的世界" : `${title} · 大椿` },
  { name: "description", content: description },
  { property: "og:site_name", content: "大椿" },
  { property: "og:locale", content: "zh_CN" },
  { property: "og:title", content: title },
  { property: "og:description", content: description },
  { property: "og:image", content: origin + (image ?? "/share.jpg") },
  { name: "twitter:card", content: "summary_large_image" },
];
