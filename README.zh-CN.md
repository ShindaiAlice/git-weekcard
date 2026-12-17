# Git Weekcard

把多个本地 Git 仓库的记录整理成一张周卡和一份私用 Markdown 周报草稿。只需一个 Python 文件，无需装包、注册或调用模型。

[下载 git_weekcard.py](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/git_weekcard.py) · [预览两种输出](https://shindaialice.github.io/git-weekcard/) · [English](README.md) · [MIT](LICENSE) · [27 秒中文演示](https://github.com/ShindaiAlice/git-weekcard/releases/download/v0.1.0/git-weekcard-zh.mp4)

[![虚构示例，一周 4 个项目，6 天有提交，共 47 次](examples/week.svg)](https://shindaialice.github.io/git-weekcard/)

## 先试一遍

下载[脚本](git_weekcard.py)，在脚本所在目录打开终端，使用 Python 3.10 或更新版本。Windows 安装了 Python 启动器时也可以用 `py`。

```sh
python git_weekcard.py --demo --card demo.svg --notes demo.md --metro demo.json
```

用浏览器打开 `demo.svg`，再看 [Markdown 草稿](examples/weekly.md)。演示使用虚构数据，不依赖 Git。

| 输出 | 包含的内容 |
| --- | --- |
| [`--card week.svg`](examples/week.svg) | 日期、时区、每日计数和项目代号。按周提交量给前四个项目分色，其余合并。 |
| [`--notes private.md`](examples/weekly.md) | **仅供私用**。按项目整理的目录名、提交标题和短哈希。对外发送前请编辑。 |
| [`--metro year.json`](examples/metro.json) | 该年提交最多的五个项目的编号和月度计数。[直接预览这份年度地图](https://shindaialice.github.io/GitMetro/?example=weekcard)。 |

周卡和 JSON 省略真实名称、路径、邮箱、提交内容和哈希。日期和活动规律仍有可能被认出。提交次数不能衡量工作质量。

## 统计自己的仓库

安装 Git，确保终端能运行 `git`。在想保存输出的目录执行，路径换成仓库或它们共同的上级目录。

```powershell
python git_weekcard.py "D:\projects" --last-week --offset +08:00 --card week.svg --notes private.md
python git_weekcard.py "D:\projects" --week 2025-11-05 --card november.svg
python git_weekcard.py "D:\projects" --email me@example.org --email work@example.org --metro year.json
```

- 默认递归查找当前目录下的 Git 工作区。跳过隐藏子目录、`venv`、`node_modules` 和目录符号链接。请只扫描可信仓库。
- 默认分别读取仓库的 `git config user.email`。可重复指定 `--email`，忽略大小写进行精确匹配。`--all-authors` 统计所有人。非空仓库没有配置邮箱时会提示选择。
- 按作者时间统计周一至周日。默认本周，`--last-week` 选上个完整周，`--week` 接受该周任意一天。默认 UTC，北京时间使用固定偏移 `--offset +08:00`。负偏移示例为 `--offset=-05:00`。
- 遍历所有本地分支和当前检出的提交，排除合并提交、仅在远程引用中的记录、未提交改动和本地缺失的历史。按完整哈希跨仓库去重，算在首个匹配的工作区。大仓库遍历需时较长。
- 未指定输出时只生成 `week.svg`。指定后只写对应文件，要求目录已存在、扩展名匹配。已有文件需要明确加 `--force`。请将私用草稿保存在版本控制之外。

## 画年度地铁图

用 `--metro` 生成 `year.json`，打开 [GitMetro](https://shindaialice.github.io/GitMetro/)，点「导入本地数据」。文件在浏览器内读取。也可以[下载 GitMetro](https://github.com/ShindaiAlice/GitMetro/releases/latest/download/GitMetro-offline.zip)，解压后直接打开 `index.html` 离线使用。

跨年周按指定日期所在年份生成地图。`--last-week` 使用今天往前七天所在年份。年度图固定按 UTC 分月，项目编号与周卡分别按提交量排名。活跃项目超过五个时标为部分数据，全年没有匹配记录时不生成地图。

## 验证

```sh
python -m unittest -v
python git_weekcard.py --help
```

测试在临时目录创建真实 Git 仓库，包括克隆和分离头指针的工作树。[报错或建议](https://github.com/ShindaiAlice/git-weekcard/issues)请用虚构示例，避免贴出私有路径或提交标题。
