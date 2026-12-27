# 网站

[首页](../README.md)

看画、认六族、点地图、读小说和全部设定，也能查一个词在哪些地方出现过。内容都直接取自仓库，站内不另存一份。

## 在本机打开

需要 Node 22.22 以上。

```sh
cd site
npm ci
npm run dev      # 边改边看
npm run build    # 生成全部页面，查断链
npm run preview  # 看构建结果
```

头一次构建要把图压成几种大小，会慢一些。

## 内容从哪里来

| 资源 | 出处 | 新增时要做的事 |
| --- | --- | --- |
| 你的作品 | `works/<短名>/目录.json` | 不用登记，自动收进来 |
| 设定 | `world/`、`stories/` | 在 `content.config.mjs` 的 `docs` 登记，漏登构建会报错 |
| 画集 | 各图集目录的 `README.md` | 照原格式写，新图集登记在 `galleries` |
| 地图 | `world/沙盘/数据/地点.json` | 改完跑 `python3 tools/sandbox/geo.py --map` |
| 旁传页 | `sidestories/` | 放进登记卡即可 |

- 会剧透的篇目在 `docs` 里写 `spoils`，页面先盖着，读者点了才看。
- 章末 `<!-- -->` 里的注释不会上页面，但仍在仓库里，谁都看得到。

## 部署你自己的

网站跑在 Cloudflare Workers 上，每一页都预先生成。先在 `cloudflare.config.ts` 把 `name` 改成你自己的名字，再：

```sh
npx cf auth login
npm run deploy
```

生成的静态页面在 `.cloudflare/output/v1/workers/default/assets`，也可以放到别的静态托管上。

页脚默认写着「《大椿》旁传，非官方作品」，请留着。`OFFICIAL_SITE=1` 只给主站用。
