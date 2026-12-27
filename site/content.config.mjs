import { existsSync, readdirSync, readFileSync } from "node:fs";

// 网站收什么，全在这里。路径从仓库根目录算起。
// world/、stories/ 与人物设定下每一篇 Markdown 都要登记在 docs 或 ignore，漏了构建会报错。
// spoils 写会说破什么，页面先盖着，读者点了才看。
// backstage: true 是幕后资料，含剧透与裁定用的数，也先盖着。SITE_SCOPE=public 构建时整篇不收。

export const sections = [
  { id: "world", title: "天下", note: "天地、历史、两族与修行，跨作品共用。" },
  { id: "peoples", title: "六族", note: "各族怎样过一生，怎样说话，长什么样。" },
  { id: "sandbox", title: "沙盘", note: "故事开篇前四十七年的天下，数目彼此对得上。" },
  { id: "stories", title: "故事", note: "萧家的一生，和可以单独讲的人。" },
];

export const docs = [
  { slug: "start", section: "world", file: "world/README.md", title: "导读" },
  { slug: "names", section: "world", file: "world/定名用法.md" },
  { slug: "land", section: "world", file: "world/天地与地理.md" },
  { slug: "chronicle", section: "world", file: "world/文明年表.md" },
  { slug: "two-peoples", section: "world", file: "world/两族与日常.md" },
  { slug: "cultivation", section: "world", file: "world/修行的本质.md" },
  { slug: "realms", section: "world", file: "world/修行境界.md" },
  { slug: "great-wall", section: "world", file: "world/无门长城.md" },
  { slug: "knockers", section: "world", file: "world/叩山兽.md" },
  { slug: "masonry", section: "world", file: "world/营造与利益.md" },
  { slug: "politics", section: "world", file: "world/当世政局.md" },
  { slug: "portraits", section: "world", file: "world/人物群像.md" },

  { slug: "folk-ren", section: "peoples", file: "world/六族/人族.md" },
  { slug: "folk-ze", section: "peoples", file: "world/六族/泽族.md" },
  { slug: "folk-jiao", section: "peoples", file: "world/六族/角族.md" },
  { slug: "folk-yu", section: "peoples", file: "world/六族/羽族.md" },
  { slug: "folk-lin", section: "peoples", file: "world/六族/林族.md" },
  { slug: "folk-scale", section: "peoples", file: "world/六族/鳞族.md" },
  { slug: "language", section: "peoples", file: "world/沙盘/语言与交流.md" },
  { slug: "yao-forms", section: "peoples", file: "works/art/人物设定/设定/妖族形体.md" },
  { slug: "design-ren", section: "peoples", file: "works/art/人物设定/设定/人族.md", title: "人族造型" },
  { slug: "design-ze", section: "peoples", file: "works/art/人物设定/设定/泽族.md", title: "泽族造型" },
  { slug: "design-jiao", section: "peoples", file: "works/art/人物设定/设定/角族.md", title: "角族造型" },
  { slug: "design-yu", section: "peoples", file: "works/art/人物设定/设定/羽族.md", title: "羽族造型" },
  { slug: "design-lin", section: "peoples", file: "works/art/人物设定/设定/林族.md", title: "林族造型" },
  { slug: "design-scale", section: "peoples", file: "works/art/人物设定/设定/鳞族.md", title: "鳞族造型" },

  { slug: "sandbox", section: "sandbox", file: "world/沙盘/README.md", title: "沙盘资料" },
  { slug: "anchors", section: "sandbox", file: "world/沙盘/锚点参数.md" },
  { slug: "waters", section: "sandbox", file: "world/沙盘/山川水文.md" },
  { slug: "practice", section: "sandbox", file: "world/沙盘/修行细则.md" },
  { slug: "ledger", section: "sandbox", file: "world/沙盘/营造钱粮.md" },
  { slug: "daily-life", section: "sandbox", file: "world/沙盘/族群与生活.md" },
  { slug: "old-days", section: "sandbox", file: "world/沙盘/往事补证.md" },
  { slug: "mute-stockade", section: "sandbox", file: "world/沙盘/哑寨.md", backstage: true, spoils: "会说破《应一声》的谜底和结局。" },
  { slug: "states", section: "sandbox", file: "world/沙盘/诸国诸部.md" },
  { slug: "cast", section: "sandbox", file: "world/沙盘/人物册.md", backstage: true },
  { slug: "opening", section: "sandbox", file: "world/沙盘/开局.md", backstage: true },
  { slug: "opening-snapshot", section: "sandbox", file: "world/沙盘/开篇快照.md", backstage: true },
  { slug: "opening-cast", section: "sandbox", file: "world/沙盘/开篇人物.md", backstage: true },
  { slug: "figures", section: "sandbox", file: "world/沙盘/图说.md" },
  { slug: "knocker-ledger", section: "sandbox", file: "world/沙盘/兽与山的账.md", backstage: true },
  { slug: "rulings", section: "sandbox", file: "world/沙盘/裁定手册.md", backstage: true },
  { slug: "sandbox-rules", section: "sandbox", file: "stories/世界沙盘.md", title: "推演约定", backstage: true },

  { slug: "xiao", section: "stories", file: "stories/xiao/README.md", title: "萧凡的一生", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "xiao-case", section: "stories", file: "stories/xiao/萧家案.md", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "xiao-case-days", section: "stories", file: "stories/xiao/案里的日子.md", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "xiao-scenes", section: "stories", file: "stories/xiao/场景与对白.md", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "threads", section: "stories", file: "stories/README.md", title: "也能单独讲的故事", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "companion", section: "stories", file: "works/companion/README.md", title: "设定解读" },
];

// 这些目录里的 Markdown 必须登记。
export const covered = ["world", "stories", "works/art/人物设定/设定"];
// 仓库根的 .private 一行写一个不公开的目录名，任何情况都不读、不收、不列名。没有这个文件就没有这样的目录。
const secret = new URL("../.private", import.meta.url);
export const forbidden = existsSync(secret) ? readFileSync(secret, "utf8").split("\n").map((l) => l.trim()).filter(Boolean) : [];

// 主站发布时设 OFFICIAL_SITE=1。别人 fork 以后不设，页脚就写明是旁传、非官方。
export const official = process.env.OFFICIAL_SITE === "1";
export const ignore = [];

// 画集从各自的 README 读标题、图注与画面文字，新添一幅只改 README。
export const galleries = [
  { slug: "two-sides", title: "山口两边", kind: "水墨设色", file: "works/art/山口两边/README.md",
    intro: "从两个人在山口初见，画到东海的寻亲铺。十景连成一卷。" },
  { slug: "sandbox", title: "沙盘图集", kind: "三维场景", file: "works/art/沙盘图集/README.md",
    intro: "萧凡出生前三十年的元日前后，同一片天底下，这些人各在做什么。" },
  { slug: "xiao-fan", title: "萧凡", kind: "水墨设色", file: "works/art/萧凡/README.md",
    intro: "同一个人，从二十岁到归山，十三身衣服。", spoils: "会说破《城没有门》的情节和结局。" },
  { slug: "knockers", title: "叩山兽", kind: "水墨设色", file: "works/art/叩山兽/README.md",
    intro: "城没有门，夜里却天天有人叫。三幅图谱，四幅场景。" },
  { slug: "film", title: "设定片剧照", kind: "三维短片", file: "works/film/shankou/README.md", stills: "works/film/shankou/剧照",
    intro: "两分十二秒的《山口两边》设定片，十二镜各取一帧。" },
];

export const figures = { file: "world/沙盘/图说.md", doc: "figures", backstageFrom: "裁定用的数" };

export const peoples = {
  dir: "works/art/人物设定",
  index: "works/art/人物设定/README.md",
  scale: "水墨/十二人同尺.webp",
  list: [
    { slug: "ren", name: "人族", doc: "design-ren", folk: "folk-ren", home: "山北，中原与诸国", line: "六族里脸最平的一支，手巧，耐饿，换水土不易病。", heights: [1.68, 1.78] },
    { slug: "ze", name: "泽族", doc: "design-ze", folk: "folk-ze", home: "天镜湖岸与大河漫滩", line: "皮肤知道水往哪里动。鳃收在贝壳一样的甲片底下。", heights: [1.62, 1.72] },
    { slug: "jiao", name: "角族", doc: "design-jiao", folk: "folk-jiao", home: "草原与山地", line: "额上一块骨盾，双角由盾的两端长出。先闻到水的那一群活下来。", heights: [2.6, 2.9] },
    { slug: "yu", name: "羽族", doc: "design-yu", folk: "folk-yu", home: "崖城与原上", line: "翼就是手臂。从远处认出一个人、一道气流，比力气要紧。", heights: [1.38, 1.5] },
    { slug: "lin", name: "林族", doc: "design-lin", folk: "folk-lin", home: "南方老林", line: "脸上是年轮，四只眼，听得见根下的水。活得久，长得慢。", heights: [2.05, 2.18] },
    { slug: "scale", name: "鳞族", doc: "design-scale", folk: "folk-scale", home: "东海沿岸与外海", line: "身上带着几列光，夜里船与船靠它招呼。", heights: [1.83, 1.98] },
  ],
  views: [
    { id: "portrait", title: "设定图", path: "水墨" },
    { id: "sheet", title: "完整设定表", path: "水墨/设定表" },
    { id: "turn", title: "三视图转身", path: "水墨/转身" },
    { id: "faces", title: "九格表情", path: "水墨/表情" },
  ],
};

// 长篇小说。目录.json 里的 published 是已审完、可以给人读的章数，没到的章不进网站。
// 章末 <!-- --> 里是幕后注释，编译时去掉。
// published 是 0 的书还没有定稿的章，网站上不露面。slug 就是网址，定了别改。
export const novels = [
  { slug: "gate", dir: "works/novels/城没有门" },
  { slug: "answer", dir: "works/novels/应一声" },
  // works/<短名>/目录.json 自动收进来，短名就是网址。写旁传不用改这个文件
  ...readdirSync(new URL("../works", import.meta.url)).filter((d) => /^[a-z0-9]+(-[a-z0-9]+)*$/.test(d) && existsSync(new URL(`../works/${d}/目录.json`, import.meta.url))).sort().map((d) => ({ slug: d, dir: `works/${d}` })),
];


// 舆图上的点由 tools/sandbox/geo.py --map 一起写出
export const map = { image: "world/沙盘/图/舆图.svg", spots: "world/沙盘/图/舆图点.json", places: "world/沙盘/数据/地点.json" };

// 旁传登记卡，一部作品一张。下划线开头的是样例，不收。
// repo 填公开主仓库的网址以后，页面才显示登记入口。lost 写打不开的那几张卡的文件名，不带 .json。
export const sidestories = { dir: existsSync(new URL("../sidestories", import.meta.url)) ? "sidestories" : "开源/骨架/sidestories", repo: "https://github.com/iiiyu/the-great-year", lost: [] };

// 其他文档里会被链到的入口，改指站内页面。
export const aliases = {
  "README.md": "/", "works/README.md": "/works", "works/art/README.md": "/gallery",
  "works/art/山口两边/README.md": "/gallery/two-sides", "works/art/沙盘图集/README.md": "/gallery/sandbox",
  "works/art/叩山兽/README.md": "/gallery/knockers",
  "works/film/shankou/README.md": "/gallery/film", "works/art/人物设定/README.md": "/peoples",
  "works/music/README.md": "/works", "works/novels/README.md": "/works",
};
