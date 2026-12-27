# 参与《大椿》

领走一个世界，用你自己的 AI 写下去。写成了，回来挂上名字。

不用 AI、自己动手写，也一样欢迎。

## 两条路

| | 旁传 | 正史 |
| --- | --- | --- |
| 作品放在哪里 | 你自己的 fork 和网站 | 主仓库 |
| 可以跟正史冲突吗 | 可以 | 不可以 |
| 怎样进来 | 提交一张登记卡 | 提 PR，满足条件后由作者定 |
| 要签贡献协议吗 | 不用 | 要 |

先写旁传。写得好，再申请进正史。

## 写一部旁传

**1. 领走世界。** 在 GitHub 上点 Fork，再取到本机：

```sh
git clone --filter=blob:none https://github.com/<你的用户名>/the-great-year.git
cd the-great-year
git remote add upstream https://github.com/iiiyu/the-great-year.git
git switch -c my-story
```

**2. 开工。** 用你惯用的 AI 编程工具打开这个目录。它会读 [AGENTS.md](AGENTS.md)。可以这样开头：

> 读 AGENTS.md 和 world/README.md。我想写一个生活在这个世界里的人。先问我三个问题，再给我三个故事方向。

费用由你自己的账号出。**密钥只留在你自己的电脑上，不要写进仓库、登记卡或 PR。**

**3. 放好。** 用一条命令起一部作品：

```sh
python3 kit/new.py 作品 salt "卖盐的第三个冬天"
```

正文写进 `works/salt/卷01/`，新设定记在同一目录的 `设定.md`。写好几章，就把 `目录.json` 里的 `published` 改成几。`volumes` 里的 `to` 是打算写到第几章，`published` 不能比它大。网站会自动收进来，网址是 `/novel/salt`。不要改 `world/` 和 `stories/`，这样以后同步主仓库不会打架。

先在本机看一眼：

```sh
cd site && npm ci && npm run dev
```

不是小说也一样，画、曲子、游戏放在哪里都行，登记时给得出网址就好。

**4. 部署。** 照 [site/README.md](site/README.md) 把网站放到你自己的 Cloudflare 或别处。页脚默认就写着「《大椿》旁传，非官方作品」，请留着，并链接回主仓库。

**5. 登记。** 从主仓库的最新版本另开一个分支：

```sh
git merge-base HEAD upstream/main        # 记下这一串，填进「基于版本」
git fetch upstream
git switch -c card upstream/main
```

只加一个文件 `sidestories/<你的用户名>--<作品短名>.json`，照[样例](sidestories/_example.json)填，检查一遍，再提 PR：

```sh
python3 kit/check_sidestories.py
```

PR 合并后，网站下一次发布时，你的作品就出现在「旁传」页上。

### 登记卡收不收，只看这些

- 自动检查通过，网址打得开，确实是这个世界的旁传。
- 提 PR 的人就是登记卡上的作者。这一条由审阅人核对。
- 不违法，不抄袭，不骚扰真人，不含露骨的性内容，不带恶意代码。
- 写明有没有用 AI。

不评好坏。收录不等于推荐，也不等于进了正史。作品由作者自己负责。

- **更新**：改自己的登记卡，再提一次 PR。
- **撤下**：删掉登记卡，提 PR，不用说理由。
- **打不开了**：先标「失联」，提醒作者。改成不合规内容的，直接撤下。

## 申请进正史

先开一个 issue 说明想加什么，免得写完才发现撞了。[贡献协议](CLA.md)开头还标着「草稿」的时候，只收 issue，不合并正史 PR，旁传登记不受影响。

PR 要满足：

1. 不违反 `world.json` 里不可推翻的几条，不改已写定作品的结局。
2. 写明时间、地点、依据，以及**书里谁知道这件事**。这四样写进正文，PR 里再抄一遍。
3. 全部自动检查通过，见下面的[检查清单](#检查清单)。
4. 牵动的旧条目一并改好，并在 PR 里列出来。
5. 添了新东西：一个人、一种活法、一个难处。只有更强的招式不算。
6. 至少两位审阅人同意，其中一位专门找矛盾。人手不够时，由作者加一位审阅人代替。
7. 公示十四天，没有未解决的硬伤。
8. 签了[贡献协议](CLA.md)，并写明哪些部分用了 AI。

八条都满足，就成为**候选**。收进正史由作者决定，不收会给一句理由。收进以后发现矛盾，可以退回候选。

### 要改哪些文件

以添一口井为例：先写进管这件事的那一篇，再照下表查有没有数据要跟着动。

| 添什么 | 正文 | 数据 | 改完再跑 |
| --- | --- | --- | --- |
| 地点、道路 | `world/沙盘/山川水文.md` | `地点.json`、`道路.json` | `python3 tools/sandbox/geo.py --check`，再加 `--map` 重画舆图 |
| 人 | `world/沙盘/人物册.md` | `人物.json` | `python3 tools/sandbox/people_check.py` |
| 国、部、势力 | `world/沙盘/诸国诸部.md` | `势力.json` | `python3 tools/sandbox/factions_check.py` |
| 价钱、工程 | `world/沙盘/营造钱粮.md` | `营造.json` | `python3 tools/sandbox/ledger.py` |
| 风俗、语言、一族的规矩 | `world/六族/`、`world/沙盘/语言与交流.md` | 多半没有 | 无 |
| 旧事 | `world/文明年表.md`、`world/沙盘/往事补证.md` | `往事.json` | 无 |

数据都在 `world/沙盘/数据/`。改过数，跑 `python3 tools/sandbox/charts.py --查` 核对，不带参数就重画数据图。新添一篇 Markdown，要在 `site/content.config.mjs` 登记，漏了构建会报错。

## 检查清单

| 检查 | 登记旁传 | 申请进正史 |
| --- | --- | --- |
| `python3 kit/check_sidestories.py` | 要 | 不用 |
| `python3 kit/check_world.py` | GitHub 上会跑 | 要 |
| `python3 kit/check_sandbox.py` | 不用 | 要 |
| `cd site && npm run build && npm run typecheck` | 不用 | 要 |

## 跟上主仓库

```sh
git fetch upstream
git merge upstream/main
```

正史变了，你的旁传不必跟着改。登记卡里的「基于版本」会说明你从哪一版写起。

授权见 [LICENSING.md](LICENSING.md)。旁传可以非商业发布，商用要先谈授权。
