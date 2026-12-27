export const page = (title: string, description: string, image?: string) => [
  { title: title === "大椿" ? "大椿 · 山口两边的世界" : `${title} · 大椿` },
  { name: "description", content: description },
  { property: "og:title", content: title },
  { property: "og:description", content: description },
  ...(image ? [{ property: "og:image", content: image }] : []),
];
