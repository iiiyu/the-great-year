# {{名字}}

用三句话讲给没听过的人：这里的人缺什么，他们为此做了什么，如今要付什么代价。

- [世界导读](world/README.md)
- [作品](works/README.md)

填的次序：`world/天地.md` → `world/年表.md` → `world/众人.md` → `world/名字怎么用.md` → `world.json`。填到第三篇就可以动笔写故事了，缺什么再回来补。

```sh
python3 kit/check_world.py                       # 查断链、漏填和不该公开的东西
python3 kit/new.py 作品 <短名> "<题名>"           # 起一部作品
```
