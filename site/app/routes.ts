import { type RouteConfig, index, route } from "@react-router/dev/routes";

export default [
  index("routes/home.tsx"),
  route("gallery", "routes/gallery.tsx"),
  route("gallery/:set", "routes/gallery-set.tsx"),
  route("gallery/:set/:n", "routes/painting.tsx"),
  route("peoples", "routes/peoples.tsx"),
  route("peoples/:race", "routes/people.tsx"),
  route("map", "routes/map.tsx"),
  route("figures", "routes/figures.tsx"),
  route("library", "routes/library.tsx"),
  route("library/:slug", "routes/doc.tsx"),
  route("novel", "routes/novel.tsx"),
  route("novel/:book", "routes/book.tsx"),
  route("novel/:book/:n", "routes/chapter.tsx"),
  route("sidestories", "routes/sidestories.tsx"),
  route("works", "routes/works.tsx"),
  route("search", "routes/search.tsx"),
  route("*", "routes/missing.tsx"),
] satisfies RouteConfig;
