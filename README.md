# Git Weekcard

Turn a folder of Git repositories into a weekly SVG you can share and a separate Markdown draft for yourself. One Python file. No accounts, packages or model calls.

[Download git_weekcard.py](https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/git_weekcard.py) · [Preview both outputs](https://shindaialice.github.io/git-weekcard/) · [简体中文](README.zh-CN.md) · [MIT](LICENSE) · [27s demo · 中文](https://github.com/ShindaiAlice/git-weekcard/releases/download/v0.1.0/git-weekcard-zh.mp4)

[![A fictional Git week with 47 commits in 4 projects across 6 days](examples/week.svg)](https://shindaialice.github.io/git-weekcard/)

## Try it in 20 seconds

Download [the script](git_weekcard.py) and open a terminal in that directory. Use Python 3.10 or later. On Windows, `py` also works if you have the Python launcher.

```sh
python git_weekcard.py --demo --card demo.svg --notes demo.md --metro demo.json
```

Open `demo.svg` in a browser. Compare the template with the [Markdown draft](examples/weekly.md). The demo uses fictional projects and works without Git.

| Output | What it includes |
| --- | --- |
| [`--card week.svg`](examples/week.svg) | Dates, time zone, daily totals and numbered projects. Up to four projects get colors. The rest share one segment. |
| [`--notes private.md`](examples/weekly.md) | **Keep private.** Folder names, commit subjects and short commit IDs grouped by project. Edit the draft before sharing. |
| [`--metro year.json`](examples/metro.json) | Counts for each month of the selected year, using aliases for the five busiest projects. [See the demo year in GitMetro](https://shindaialice.github.io/GitMetro/?example=weekcard). |

The card and JSON omit names, paths, emails, commit messages and hashes. Dates and patterns can still identify work. These counts describe Git history, not productivity.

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

Create `year.json` with `--metro`, open [GitMetro](https://shindaialice.github.io/GitMetro/) and choose **Open local data**. Files are read in your browser. To work entirely offline, [download GitMetro](https://github.com/ShindaiAlice/GitMetro/releases/latest/download/GitMetro-offline.zip), extract it and open `index.html`.

The year comes from the selected date, even if the week crosses New Year. For `--last-week` it comes from today minus seven days. The map always uses UTC calendar months. Weekly and yearly project numbers are ranked separately. More than five active projects mark the year as partial. A year with zero matches cannot make a map.

## Development

```sh
python -m unittest -v
python git_weekcard.py --help
```

Tests build disposable Git repositories, including a clone and a detached worktree. [Report a problem](https://github.com/ShindaiAlice/git-weekcard/issues) with a fictional reproduction. Remove private paths and commit subjects first.
