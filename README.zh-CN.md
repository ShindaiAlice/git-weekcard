# Git Weekcard

把多个本地 Git 仓库的记录整理成周卡、12 周日历和私用 Markdown 周报草稿。只需一个 Python 文件，无需装包、注册或调用模型。

[下载 git_weekcard.py](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/git_weekcard.py) · [交互预览](https://shindaialice.github.io/git-weekcard/zh.html) · [离线预览包](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/Git-Weekcard-offline.zip) · [English](README.md) · [代码许可 MIT](LICENSE) · [插画说明](docs/ARTWORK.md) · [43 秒中文演示](https://github.com/ShindaiAlice/git-weekcard/releases/download/v0.6.0/git-weekcard-zh.mp4)

[![Git Weekcard 书页配色示例，一周 4 个项目，6 天有提交，共 47 次](docs/preview-zh.png)](https://shindaialice.github.io/git-weekcard/zh.html)

## 先试一遍

下载[脚本](git_weekcard.py)，在脚本所在目录打开终端，使用 Python 3.10 或更新版本。Windows 安装了 Python 启动器时也可以用 `py`。

```sh
python git_weekcard.py --demo --lang zh --theme storybook --card demo.svg --notes demo.md --group-by day --metro demo.json
```

用浏览器打开 `demo.svg`，再看 [Markdown 草稿](examples/daily.zh-CN.md)。演示使用虚构数据，不依赖 Git。

在[预览页](https://shindaialice.github.io/git-weekcard/zh.html)选择「分享周卡」「12 周日历」「私用草稿」或「年度统计」。点「放大预览」看细节，按 Esc 回到书页。周卡可切换「书页」和「经典」配色，示例下载和命令会一起切换。

选择「当前目录」再复制命令，在自己的终端里运行。网页始终展示虚构数据，不会读取本地仓库。

脚本默认使用[经典配色](examples/week.zh-CN.svg)。加上 `--theme storybook` 可生成[书页配色](examples/storybook.zh-CN.svg)，两种配色的统计规则一致。导出的 SVG 自带矢量图形和文字，无需加载网页插画。

| 输出 | 包含的内容 |
| --- | --- |
| [`--card week.svg`](examples/week.zh-CN.svg) | 日期、时区、每日计数和项目代号。按周提交量给前四个项目分色，其余合并。 |
| [`--calendar history.svg`](examples/calendar-storybook.zh-CN.svg) | 最近 12 周的每日提交量、每周小计、活跃天数、最长连续天数和单日最高记录。 |
| [`--notes private.md`](examples/daily.zh-CN.md) | **仅供私用**。按项目或日期整理的目录名、提交标题和短哈希。对外发送前请编辑。 |
| [`--metro year.json`](examples/metro.json) | 该年提交最多的五个项目的编号和月度计数。[直接预览这份年度地图](https://shindaialice.github.io/GitMetro/?example=weekcard)。 |

周卡、日历和 JSON 省略真实名称、路径、邮箱、提交内容和哈希。日期和活动规律仍有可能被认出。提交次数不能衡量工作质量。

## 一张图回顾 12 周

[打开日历预览](https://shindaialice.github.io/git-weekcard/zh.html?view=calendar) · [经典配色](examples/calendar.zh-CN.svg) · [书页配色](examples/calendar-storybook.zh-CN.svg)

```sh
python git_weekcard.py --demo --lang zh --theme storybook --calendar demo.svg
python git_weekcard.py . --last-week --offset +08:00 --lang zh --calendar history.svg --card week.svg --compare
```

每列从周一开始，最后一格是所选周的周日。上面的第二条命令统计最近 12 个完整周，同时输出两周对比卡。两张图共用同一次扫描。单独使用 `--calendar` 时只生成日历。用 `--week 2025-11-05` 回看指定周，或省略日期参数把本周包含在内。

格子颜色按这 84 天的最高值分级，空白表示零。连续天数只计算图中区间，最高值并列时显示最早一天。若同时生成私用草稿，正文仍只包含所选周。

[![示例日历，49 个活跃日共 155 次提交](examples/calendar-storybook.zh-CN.svg)](https://shindaialice.github.io/git-weekcard/zh.html?view=calendar)

## 和前一周对比

在预览中勾选 **对比前一周**，或者给命令加 `--compare`。彩色宽柱按项目拆分所选周，右侧细柱是前一周同一天。示例从 35 次增加到 47 次。点「放大预览」可以查看每日数字。

[查看对比周卡](examples/storybook-compare.zh-CN.svg) · [查看包含两周小计的私用草稿](examples/daily-compare.zh-CN.md)

```sh
python git_weekcard.py --demo --compare --lang zh --theme storybook --card compare.svg
python git_weekcard.py . --last-week --compare --offset +08:00 --lang zh --card report.svg --notes private.md --group-by day
```

两周都按同一时区、作者筛选和去重方式统计。脚本只读一次 Git 历史，草稿开头列出两周每日总数和差值，正文只列所选周的提交。没有记录时计为零。使用 `--last-week` 对比最近两个完整周，本周尚未结束时请留意统计区间。GitMetro 年度数据不受此选项影响。

## 按天回顾

默认按项目分组并使用英文。`--lang zh` 将周卡和笔记的标题、星期及统计说明切换成中文，原始提交标题保持不变。`--group-by day` 需要同时指定 `--notes`，按作者时间把不同仓库的提交合并到同一天，跳过没有匹配记录的日期。周卡和笔记使用相同的时区偏移。

## 统计自己的仓库

安装 Git，确保终端能运行 `git`。在想保存输出的目录执行，路径换成仓库或它们共同的上级目录。

```powershell
python git_weekcard.py "D:\projects" --last-week --offset +08:00 --lang zh --card week.svg --notes private.md --group-by day
python git_weekcard.py "D:\projects" --week 2025-11-05 --card november.svg
python git_weekcard.py "D:\projects" --email me@example.org --email work@example.org --metro year.json
```

- 默认递归查找当前目录下的 Git 工作区。跳过隐藏子目录、`venv`、`node_modules` 和目录符号链接。请只扫描可信仓库。
- 默认分别读取仓库的 `git config user.email`。可重复指定 `--email`，忽略大小写进行精确匹配。`--all-authors` 统计所有人。非空仓库没有配置邮箱时会提示选择。
- 按作者时间统计周一至周日。默认本周，`--last-week` 选上个完整周，`--week` 接受该周任意一天。默认 UTC，北京时间使用固定偏移 `--offset +08:00`。负偏移示例为 `--offset=-05:00`。
- 遍历所有本地分支和当前检出的提交，排除合并提交、仅在远程引用中的记录、未提交改动和本地缺失的历史。按完整哈希跨仓库去重，算在首个匹配的工作区。大仓库遍历需时较长。
- 未指定输出时只生成 `week.svg`。指定后只写对应文件，要求目录已存在、扩展名匹配。已有文件需要明确加 `--force`。请将私用草稿保存在版本控制之外。

## 画年度地铁图

用 `--metro-link` 在终端直接输出[交互地图链接](https://shindaialice.github.io/GitMetro/#map=1.2025.night.3.12-15-21-0-32-17-0-15-36-19-41-21.0-0-12-11-8-20-18-7-0-18-24-7.6-13-0-0-11-12-7-9-0-4-11-3.0-0-0-5-4-0-6-2-8-5-7-0)。单独指定它时不写文件，也不会打开浏览器或上传数据。与其他输出一起使用时，标准输出只打印链接，便于复制。拿到链接的人可以看到年份、最多五条线路的每月计数、展示设置和数据标记。命令日志或剪贴板里也可能保留链接，请先确认这些信息可以分享。

```sh
python git_weekcard.py --demo --metro-link
```

用 `--metro` 生成 `year.json`，打开 [GitMetro](https://shindaialice.github.io/GitMetro/)，点「导入本地数据」。文件在浏览器内读取。也可以[下载 GitMetro](https://github.com/ShindaiAlice/GitMetro/releases/latest/download/GitMetro-offline.zip)，解压后直接打开 `index.html` 离线使用。

跨年周按指定日期所在年份生成地图。`--last-week` 使用今天往前七天所在年份。年度图固定按 UTC 分月，项目编号与周卡分别按提交量排名。活跃项目超过五个时标为部分数据，全年没有匹配记录时不生成地图。

## 离线预览

解压[离线预览包](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/Git-Weekcard-offline.zip)，双击 `zh.html`。中英文页面、示例下载和脚本都可以断网使用。查看 GitHub 文档和在线年度地图需要联网。

## 验证

```sh
python -m unittest -v
python scripts/build_preview.py Git-Weekcard-offline.zip
python git_weekcard.py --help
```

测试在临时目录创建真实 Git 仓库，包括克隆和分离头指针的工作树。[报错或建议](https://github.com/ShindaiAlice/git-weekcard/issues)请用虚构示例，避免贴出私有路径或提交标题。

可选的网页检查需要 Edge 和可解析的 `playwright-core`。运行 `node scripts/calendar.cjs`，或把离线包解压目录作为最后一个参数，核对中英文下载内容。
