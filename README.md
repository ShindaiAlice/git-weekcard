# Git Weekcard

Turn a folder of Git repositories into a weekly card, a 12-week calendar and a separate Markdown draft for yourself. One Python file. No accounts, packages or model calls.

[Download git_weekcard.py](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/git_weekcard.py) · [Interactive preview](https://shindaialice.github.io/git-weekcard/) · [Offline preview](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/Git-Weekcard-offline.zip) · [简体中文](README.zh-CN.md) · [MIT code](LICENSE) · [Artwork](docs/ARTWORK.md) · [43s demo · 中文](https://github.com/ShindaiAlice/git-weekcard/releases/download/v0.6.0/git-weekcard-zh.mp4)

[![Git Weekcard with a sample of 47 commits in 4 projects across 6 days](docs/preview.png)](https://shindaialice.github.io/git-weekcard/)

## Try it in 20 seconds

Download [the script](git_weekcard.py) and open a terminal in that directory. Use Python 3.10 or later. On Windows, `py` also works if you have the Python launcher.

```sh
python git_weekcard.py --demo --theme storybook --card demo.svg --notes demo.md --metro demo.json
```

Open `demo.svg` in a browser. Compare the template with the [Markdown draft](examples/weekly.md). The demo uses fictional projects and works without Git.

In the [interactive preview](https://shindaialice.github.io/git-weekcard/), choose **Share card**, **12 weeks**, **Private notes** or **Year in Git**. Select **View larger** to inspect the sample. Escape returns to the spread. Switching the card palette updates the SVG download and the command together.

Select **Current directory** to copy a command to run in your terminal. The browser always displays fictional data and never reads your repositories.

The CLI defaults to [Classic](examples/week.svg). Pass `--theme storybook` for [Storybook](examples/storybook.svg). Both use the same counts. The SVG is self-contained and includes only vector shapes and text.

| Output | What it includes |
| --- | --- |
| [`--card week.svg`](examples/week.svg) | Dates, time zone, daily totals and numbered projects. Up to four projects get colors. The rest share one segment. |
| [`--calendar history.svg`](examples/calendar-storybook.svg) | 84 daily counts, weekly totals, active days, longest streak and peak day. |
| [`--notes private.md`](examples/weekly.md) | **Keep private.** Folder names, commit subjects and short commit IDs grouped by project. Edit the draft before sharing. |
| [`--metro year.json`](examples/metro.json) | Counts for each month of the selected year, using aliases for the five busiest projects. [See the demo year in GitMetro](https://shindaialice.github.io/GitMetro/?example=weekcard). |

Both SVGs and the JSON omit names, paths, emails, commit messages and hashes. Dates and patterns can still identify work. These counts describe Git history, not productivity.

## See twelve weeks on one page

[Try the calendar](https://shindaialice.github.io/git-weekcard/?view=calendar) · [Classic SVG](examples/calendar.svg) · [Storybook SVG](examples/calendar-storybook.svg)

```sh
python git_weekcard.py --demo --theme storybook --calendar demo.svg
python git_weekcard.py . --last-week --calendar history.svg --card week.svg --compare
```

Each column starts on Monday. The last cell is the Sunday of the selected week. The second command covers the last 12 complete weeks and produces a comparison card in the same scan. Use `--calendar` alone for just the calendar, `--week 2025-11-05` for an earlier period or omit dates to include the current week.

Colors scale to the busiest day in the 84-day window. Blank cells mean zero. Streaks stop at the window boundaries and ties show the earliest peak day. If you also generate notes, the commit list still covers just the selected week.

[![Calendar with 155 fictional commits on 49 active days](examples/calendar-storybook.svg)](https://shindaialice.github.io/git-weekcard/?view=calendar)

## Compare consecutive weeks

Select **Compare prior week** in the preview or add `--compare`. The wide bars show the selected week by project. The narrow bars use the same scale for the preceding Monday through Sunday. In the demo, the count rises from 35 to 47.

[Comparison SVG](examples/storybook-compare.svg) · [Sample notes with daily changes](examples/weekly-compare.md)

```sh
python git_weekcard.py --demo --compare --theme storybook --card compare.svg
python git_weekcard.py . --last-week --compare --card report.svg --notes private.md
```

The script reads Git history once with the same offset, author filter and deduplication for both periods. Notes include a daily comparison table and list commit details only for the selected week. Empty days count as zero. Use `--last-week` to compare two completed weeks. The current week may still be in progress. Annual GitMetro data stays unchanged.

## Read your week day by day

Group [private notes](examples/daily.zh-CN.md) by author date across repositories with `--notes daily.md --group-by day`. Active dates follow the card’s fixed offset, with commits ordered by author time. The default grouping is `project`. Use `--lang zh` for [a Chinese card](examples/week.zh-CN.svg) and Chinese report headings. Commit subjects stay in their original language.

```sh
python git_weekcard.py --demo --lang zh --group-by day --notes daily.md --card zh.svg
```

## Use local repositories

Pass one working tree or a parent directory. Git must be available on your PATH. Run in a folder where you want the files written.

```sh
python git_weekcard.py ~/code --last-week --card week.svg --notes private.md
python git_weekcard.py ~/code --week 2025-11-05 --offset +08:00 --card november.svg
python git_weekcard.py ~/code --email me@example.org --email work@example.org --metro year.json
```

- Replace `~/code` with a local path such as `"D:\projects"`. The default is the current directory. The scanner searches nested working trees and skips hidden subdirectories, virtual environments named `venv`, `node_modules` and directory symlinks. Use trusted repositories.
- By default each repository uses its configured `git config user.email`. Repeat `--email` for exact, case-insensitive matches, or use `--all-authors` to include everyone. An unconfigured, nonempty repository requires an explicit choice.
- Weeks run Monday through Sunday, using Git author dates in UTC. `--last-week` selects the last complete week. `--week` accepts any date in a week. Set a fixed offset with `--offset +08:00` or `--offset=-05:00`. The default is this week.
- All local branches and the checked-out commit count. Merges, remote-only refs, uncommitted changes and unavailable history are excluded. The first matching working tree gets each full commit hash once, even across clones. Large histories can take time to traverse.
- With no output options you get `week.svg`. Otherwise only requested files are written. Use existing directories and the indicated extensions. Existing files require `--force`. Keep private drafts out of version control.

## Make a year map

Run `python git_weekcard.py --demo --metro-link` to print [an interactive map link](https://shindaialice.github.io/GitMetro/#map=1.2025.night.3.12-15-21-0-32-17-0-15-36-19-41-21.0-0-12-11-8-20-18-7-0-18-24-7.6-13-0-0-11-12-7-9-0-4-11-3.0-0-0-5-4-0-6-2-8-5-7-0). The script builds the link locally without opening a browser or uploading data. With only `--metro-link` it writes no files. When combined with file outputs it prints only the link to stdout.

Anyone with the link can read the year, monthly counts for up to five routes, display options and data flags. Keep this in mind when sharing terminal logs or clipboard contents.

Create `year.json` with `--metro`, open [GitMetro](https://shindaialice.github.io/GitMetro/) and choose **Open local data**. Files are read in your browser. To work entirely offline, [download GitMetro](https://github.com/ShindaiAlice/GitMetro/releases/latest/download/GitMetro-offline.zip), extract it and open `index.html`.

The year comes from the selected date, even if the week crosses New Year. For `--last-week` it comes from today minus seven days. The map always uses UTC calendar months. Weekly and yearly project numbers are ranked separately. More than five active projects mark the year as partial. A year with zero matches cannot make a map.

## Offline preview

Unzip the [offline preview](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/Git-Weekcard-offline.zip) and open `index.html`. Both languages, all sample downloads and the Python script are included. GitHub documentation and the hosted GitMetro map require a connection.

## Development

```sh
python -m unittest -v
python scripts/build_preview.py Git-Weekcard-offline.zip
python git_weekcard.py --help
```

Tests build disposable Git repositories, including a clone and a detached worktree. [Report a problem](https://github.com/ShindaiAlice/git-weekcard/issues) with a fictional reproduction. Remove private paths and commit subjects first.

Optional browser test with Edge and `playwright-core` on the Node path. Run `node scripts/calendar.cjs`. Pass the extracted offline directory as an argument to also verify downloaded bytes.
