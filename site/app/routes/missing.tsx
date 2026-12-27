export function loader() { throw new Response("没有这一页", { status: 404 }); }
export default function Missing() { return null; }
