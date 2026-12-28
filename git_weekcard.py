#!/usr/bin/env python3
"""Local Git activity, split into a share card and optional private notes."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess as sp
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

VERSION = "0.6.0"
UTC = timezone.utc
DAY = timedelta(days=1)
WEEKS = 12
DAYS = WEEKS * 7
DEMO = date(2025, 11, 3)
COLORS = ("#6853e9", "#21b695", "#ff845b", "#edb333", "#8993aa")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEKDAYS_ZH = tuple("周" + c for c in "一二三四五六日")


@dataclass
class Activity:
    name: str
    days: list[int] = field(default_factory=lambda: [0] * 7)
    months: list[int] = field(default_factory=lambda: [0] * 12)
    notes: list[tuple[int, int, str, str]] = field(default_factory=list)
    previous: list[int] = field(default_factory=lambda: [0] * 7)
    history: list[int] = field(default_factory=list)


def discover(root: Path):
    if not root.is_dir():
        raise ValueError(f"Directory not found: {root}")

    def failed(error):
        raise error

    for folder, dirs, files in os.walk(root, onerror=failed):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in
                         {"node_modules", "venv", "__pycache__"} and not os.path.islink(Path(folder) / d))
        if (Path(folder) / ".git").is_dir() or ".git" in files:
            yield Path(folder)


def git_env():
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"):
        env.pop(key, None)
    return dict(env, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")


def offset(value):
    match = re.fullmatch(r"([+-])([01][0-9]|2[0-3]):([0-5][0-9])", value)
    if not match:
        raise argparse.ArgumentTypeError("use a UTC offset, for example +08:00 or --offset=-05:00")
    sign, hour, minutes = match.groups()
    return timezone(timedelta(hours=int(hour), minutes=int(minutes)) * (1 if sign == "+" else -1))


def collect(root, monday, year, emails, all_authors, notes, metro, zone, compare=False, calendar=False):
    rows, seen = [], set()
    start = (monday - date(1970, 1, 1)).days * 86400 - int(zone.utcoffset(None).total_seconds())
    jan = (date(year, 1, 1) - date(1970, 1, 1)).days * 86400
    end = jan + (date(year, 12, 31).timetuple().tm_yday * 86400)
    env = git_env()
    for repo in discover(root):
        git = ["git", "--no-pager", "-C", str(repo)]
        opts = dict(env=env, stdin=sp.DEVNULL, stdout=sp.PIPE)
        head = sp.run(git + ["rev-parse", "--verify", "--quiet", "HEAD"], **opts)
        if head.returncode not in (0, 1):
            raise ValueError(f"Cannot read {repo}")
        row = Activity(repo.name)
        if calendar:
            row.history = [0] * DAYS
        rows.append(row)
        if head.returncode and not sp.run(git + ["for-each-ref", "--count=1", "refs/heads"], check=True, **opts).stdout:
            continue
        wanted = {e.casefold() for e in emails}
        if not (all_authors or wanted):
            config = sp.run(git + ["config", "--get", "user.email"], **opts)
            email = config.stdout.decode("utf-8", "replace").strip()
            if not email:
                raise ValueError(f"No Git email in {repo}. Use --email ADDRESS or --all-authors.")
            wanted.add(email.casefold())

        # Read author timestamps directly. Git's --since would prune by committer date.
        fmt = "%H%x00%at%x00%ae" + ("%x00%s" if notes else "")
        command = git + ["log", "--no-merges", "--no-patch", "--no-notes", "--no-show-signature",
                         "--encoding=UTF-8", "--format=tformat:" + fmt, "--branches"]
        if head.returncode == 0:
            command.append("HEAD")
        with sp.Popen(command + ["--"], **opts) as process:
            for line in process.stdout:
                sha, ts, author, *subject = line.rstrip(b"\r\n").split(b"\0", 3)
                stamp = int(ts)
                day = (stamp - start) // 86400
                annual = metro and jan <= stamp < end
                prior = compare and -7 <= day < 0
                recent = calendar and 7 - DAYS <= day < 7
                if not (prior or recent or 0 <= day < 7 or annual) or sha in seen:
                    continue
                if not all_authors and author.decode("utf-8", "replace").casefold() not in wanted:
                    continue
                seen.add(sha)
                if annual:
                    row.months[datetime.fromtimestamp(stamp, UTC).month - 1] += 1
                if recent:
                    row.history[day + DAYS - 7] += 1
                if prior:
                    row.previous[day + 7] += 1
                if 0 <= day < 7:
                    row.days[day] += 1
                    if notes:
                        row.notes.append((day, stamp, sha[:10].decode(), subject[0].decode("utf-8", "replace")))
            if process.wait():
                raise ValueError(f"Git log failed in {repo}")
    if not rows:
        raise ValueError("No Git working trees found. Pass a repository or its parent directory.")
    return rows


def demo():
    samples = [
        ("orchard", [4, 2, 5, 3, 6, 1, 0], [12, 15, 21, 0, 32, 17, 0, 15, 36, 19, 41, 21],
         ["Move filters into the toolbar", "Remember the active view", "Test keyboard navigation"]),
        ("paper-kite", [2, 5, 3, 0, 4, 0, 0], [0, 0, 12, 11, 8, 20, 18, 7, 0, 18, 24, 7],
         ["Cache the font manifest", "Fix page breaks", "Document print settings"]),
        ("lighthouse", [1, 2, 0, 2, 1, 2, 0], [6, 13, 0, 0, 11, 12, 7, 9, 0, 4, 11, 3],
         ["Add a retry limit", "Add a timeout fixture", "Refresh example output"]),
        ("sidecar", [0, 1, 0, 1, 2, 0, 0], [0, 0, 0, 5, 4, 0, 6, 2, 8, 5, 7, 0],
         ["Improve error messages", "Update the changelog", "Tag the release"]),
    ]
    previous = [[2, 4, 2, 1, 4, 1, 0], [1, 1, 4, 4, 2, 2, 0],
                [0, 1, 1, 1, 1, 0, 0], [1, 0, 0, 0, 1, 0, 1]]
    rows = []
    for i, (name, days, months, titles) in enumerate(samples):
        row = Activity(name, days, months, previous=previous[i])
        for d, count in enumerate(days):
            for n in range(count):
                key = i * 100 + d * 10 + n
                title = titles[len(row.notes) % 3]
                row.notes.append((d, d * 10 + n, f"{(key + 1) * 2654435761:010x}", f"{title} (#{key + 1})"))
        rows.append(row)
    return rows


def alias(number):
    return f"project-{number:02}"


def snapshot(rows, year, sample):
    annual = sorted((r for r in rows if sum(r.months)), key=lambda r: -sum(r.months))
    if not annual:
        raise ValueError(f"No matching commits in {year}. Check the year and author for your GitMetro output.")
    if any(max(r.months) > 1_000_000 for r in annual[:5]):
        raise ValueError("Monthly count exceeds GitMetro's limit.")
    return dict(version=1, user="local", year=year, partial=len(annual) > 5, demo=sample,
                lines=[dict(repo="local/" + alias(i), counts=row.months)
                       for i, row in enumerate(annual[:5], 1)])


def metro_link(data):
    """GitMetro link v1, using the night theme and animated trains."""
    flags = 1 + 2 * data["demo"] + 4 * data["partial"]
    routes = ("-".join(map(str, line["counts"])) for line in data["lines"])
    return f"https://shindaialice.github.io/GitMetro/#map=1.{data['year']}.night.{flags}." + ".".join(routes)


def literal(text):
    text = "".join(c if c.isprintable() else " " for c in text).strip() or "(empty)"
    fence = "`" * (max(map(len, re.findall(r"`+", text)), default=0) + 1)
    return f"{fence} {text} {fence}"


def week_totals(rows, previous=False):
    series = [r.previous if previous else r.days for r in rows]
    return [sum(values) for values in zip(*series)] if series else [0] * 7


def change(value):
    return f"{value:+,}" if value else "0"


def markdown(rows, monday, sample, zone, zh=False, by_day=False, compare=False):
    heading = "Git 周报" if zh else "Git week"
    result = [f"# {heading} · {monday} – {monday + 6 * DAY} {zone}", "",
              "> 私用草稿，含项目目录名、提交标题和短哈希。" if zh else
              "> Private notes · Includes folder names, commit subjects and short IDs.", ""]
    if sample:
        result.extend(["> 数据为虚构示例。" if zh else "> Fictional demo data.", ""])
    active = [r for r in rows if sum(r.days)]
    names = Counter(r.name for r in active)
    groups = {}
    weekdays = WEEKDAYS_ZH if zh else WEEKDAYS
    if compare:
        current, previous = week_totals(rows), week_totals(rows, True)
        header = ["周一开始", *weekdays, "合计"] if zh else ["Week of", *weekdays, "Total"]
        result.extend(["## 提交量对比" if zh else "## Commits by week", "",
                       "| " + " | ".join(header) + " |", "| --- |" + " ---: |" * 8])
        for start, days in ((monday, current), (monday - 7 * DAY, previous)):
            result.append(f"| {start} | " + " | ".join(map(str, [*days, sum(days)])) + " |")
        diff = [change(a - b) for a, b in zip(current, previous)]
        diff.append(change(sum(current) - sum(previous)))
        result.extend([("| 变化 | " if zh else "| Change | ") + " | ".join(diff) + " |", ""])
    for i, row in enumerate(active, 1):
        name = literal(row.name) + (f" ({alias(i)})" if names[row.name] > 1 else "")
        for day, stamp, sha, title in row.notes:
            key = (day, f"{monday + day * DAY} · {weekdays[day]}") if by_day else (i, name)
            entry = (name + " · " if by_day else "") + f"{literal(title)} · `{sha}`"
            groups.setdefault(key, []).append((stamp, sha, entry))
    for (_, label), items in sorted(groups.items()):
        result.extend([f"## {label} · {len(items)}", ""])
        result.extend("- " + entry for _, _, entry in sorted(items))
        result.append("")
    if not active:
        result.append("本周没有匹配的提交。" if zh else "No matching commits this week.")
    return "\n".join(result).rstrip() + "\n"


def card_frame(title, desc, start, end, zone, sample, zh, theme):
    """Shared 960 × 508 paper, title, date range and drawing helpers."""
    story = theme == "storybook"
    ink, muted = ("#41273a", "#725362") if story else ("#1b253e", "#59657a")
    paper, edge, rule = ("#fffaf4", "#ebd4bd", "#eddbc6") if story else ("#fbfaf6", "#dedfdc", "#e3e5e4")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 508" width="960" height="508" '
           'role="img" aria-labelledby="title desc">',
           f'<title id="title">{title}</title>',
           f'<desc id="desc">{desc}</desc>',
           f'<rect x="1" y="1" width="958" height="506" rx="29" fill="{paper}" stroke="{edge}" stroke-width="2"/>',
           '<g font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif">']

    def text(x, y, content, size=18, color=ink, weight=600, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{content}</text>')

    def rect(x, y, w, h, radius, fill):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>')

    if story:
        # Keep the ribbon and gold rule self-contained when sharing the SVG.
        svg.append('<rect x="10" y="10" width="940" height="488" rx="21" fill="none" stroke="#e9ceaa"/>'
                   '<path d="M453 0h54v75l-27-13-27 13Z" fill="#ac2c56"/>'
                   '<path d="M458 0v67l22-11 22 11V0" fill="none" stroke="#efbb8b"/>'
                   '<path d="M480 16q2 15 16 17-14 2-16 17-2-15-16-17 14-2 16-17Z" fill="#ffe6ac"/>')
        svg.append('<g transform="translate(35,24)" fill="#ae345a">'
                   '<path d="M2 15q13-1 22 6 9-7 22-6v24q-13-1-22 4-9-5-22-4Z"/>'
                   '<path d="M24 22Q16 15 6 13v21q11 2 18 7 7-5 18-7V13q-10 2-18 9Z" '
                   'fill="#fff7e7" stroke="#ae345a" stroke-width="2"/>'
                   '<path d="M23 22h2v18h-2ZM32 17v15l3-4 3 1V15Z"/>'
                   '<path d="M24 1q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9Z" fill="#e0a34c"/></g>')
    else:
        rect(38, 28, 42, 42, 12, ink)
        for i, h in enumerate((13, 24, 18)):
            rect(47 + i * 9, 61 - h, 6, h, 3, ("#a89aff", "#54d8b8", "#ffa17e")[i])
    text(94, 58, "Git Weekcard", 26, weight=750)
    if sample:
        rect(274, 34, 74, 29, 14, "#fbe4e8" if story else "#eae6fd")
        text(311, 54, "示例" if zh else "DEMO", 14, "#b3315d" if story else COLORS[0], 700, "middle")
    text(920, 56, f"{start}  –  {end}   {zone}", 19, muted, 500, "end")
    rect(40, 96, 880, 2, 1, rule)
    rect(40, 408, 880, 2, 1, rule)
    if story:
        for y in (97, 409):
            svg.append(f'<path d="M455 {y}h50m-34 0 9-5 9 5-9 5Z" fill="#d79a4a" stroke="#d79a4a"/>')
    return svg, text, rect, ink, muted


def card(rows, monday, sample, zone, zh=False, theme="classic", compare=False):
    """Draw only counts, dates and rank labels. No Git strings enter this function's output."""
    active = [r.days for r in rows if sum(r.days)]
    groups = active[:4]
    labels = [f"项目 {i + 1:02}" if zh else alias(i + 1) for i in range(len(groups))]
    if len(active) > 4:
        groups.append(list(map(sum, zip(*active[4:]))))
        labels.append("其他" if zh else "others")
    days = week_totals(rows)
    previous = week_totals(rows, True) if compare else [0] * 7
    total, high = sum(days), max(days + previous) or 1
    title = ("Demo · " if sample else "") + f"Git Weekcard · {monday} to {monday + 6 * DAY} {zone}"
    weekdays = WEEKDAYS_ZH if zh else WEEKDAYS
    details = ", ".join(f"{d} {v}" for d, v in zip(weekdays, days))
    desc = f"{total} commits across {len(active)} projects. {details}."
    if zh:
        title = ("示例 · " if sample else "") + f"Git 周卡 · {monday} 至 {monday + 6 * DAY} {zone}"
        desc = f"{len(active)} 个项目，共 {total} 次提交。{details}。"
    if compare:
        before = sum(previous)
        delta = change(total - before)
        prior_days = ", ".join(f"{d} {v}" for d, v in zip(weekdays, previous))
        desc += (f" 前一周从 {monday - 7 * DAY} 开始，共 {before} 次，变化 {delta}。{prior_days}。" if zh else
                 f" Previous week of {monday - 7 * DAY}: {before} commits. Change {delta}. {prior_days}.")
    story = theme == "storybook"
    colors = ("#b3315d", "#e6a04e", "#589694", "#996aaa", "#516082") if story else COLORS
    svg, text, rect, ink, muted = card_frame(title, desc, monday, monday + 6 * DAY, zone, sample, zh, theme)
    text(38, 213 if compare else 231, f"{total:,}", min(102 if compare else 114, 346 // len(f"{total:,}")), weight=750)
    text(43, 247 if compare else 269, "次提交" if zh else ("commit" if total == 1 else "commits"), 27, muted)
    if compare:
        shade = "#927687" if story else "#738199"
        rect(44, 273, 13, 13, 3, shade)
        label = (f"前一周 {before:,}  ·  {delta}" if zh else f"Prev. {before:,}  ·  {delta}")
        text(66, 286, label, min(18, 312 // len(label)), muted)
    for y, count, noun, unit in [(327, sum(map(bool, days)), "active day", "个活跃日"),
                                 (365, len(active), "project", "个项目")]:
        text(44, y, f"{count}  {unit}" if zh else f"{count}  {noun}{'' if count == 1 else 's'}", 21)
    for d, value in enumerate(days):
        x = 311 + d * 94
        width = 42 if compare else 62
        left = x - (34 if compare else 31)
        track = "#f5eae4" if story else "#edeef0"
        rect(left, 160, width, 188, 11, track)
        y = 348
        segments = [(colors[i], g[d]) for i, g in enumerate(groups) if g[d]]
        height = max(round(188 * value / high), len(segments) * 6)
        free = height - len(segments) * 6
        before = 0
        for color, n in segments:
            size = 4 + round(free * (before + n) / value) - round(free * before / value)
            before += n
            y -= size
            rect(left, y, width, size, min(10, size // 2), color)
            y -= 2
        if compare:
            prior = previous[d]
            ph = max(4, round(188 * prior / high)) if prior else 0
            rect(x + 14, 160, 20, 188, 9, track)
            if ph:
                rect(x + 14, 348 - ph, 20, ph, min(8, ph // 2), shade)
            text(x - 13, 334 - height, f"{value:,}", min(19, 60 // len(f"{value:,}")), ink, 700, "middle")
            text(x + 24, 334 - ph, f"{prior:,}", min(16, 50 // len(f"{prior:,}")), muted, 600, "middle")
        else:
            text(x, 334 - height, f"{value:,}", 19 if value < 10000 else 13, ink, 700, "middle")
        text(x, 381, weekdays[d], 17, muted, 600, "middle")
    for i, group in enumerate(groups):
        x = 40 + 880 // max(len(groups), 3) * i
        rect(x, 451, 15, 15, 5, colors[i])
        text(x + 23, 465, labels[i], 16, muted)
        text(x + 116, 465, f"{sum(group):,}", 17 if sum(group) < 10000 else 12, weight=700)
    if not active:
        text(40, 465, "本周没有匹配的提交" if zh else "No matching commits this week", 18, muted)
    return "\n".join(svg + ["</g>", "</svg>", ""])


def calendar_totals(rows, sample):
    if not sample:
        return [sum(day) for day in zip(*(row.history for row in rows))] or [0] * DAYS
    # Ten earlier fictional weeks, followed by the same two weeks as --compare.
    earlier = [
        [0, 1, 2, 0, 1, 3, 0], [1, 2, 1, 0, 0, 3, 0],
        [3, 1, 1, 0, 0, 2, 0], [0, 3, 4, 2, 5, 1, 0],
        [1, 4, 1, 0, 2, 0, 0], [3, 0, 0, 2, 4, 1, 0],
        [2, 2, 0, 0, 1, 0, 0], [0, 1, 0, 0, 2, 0, 0],
        [2, 0, 0, 3, 1, 0, 1], [0, 0, 0, 2, 0, 2, 0],
    ]
    return [n for week in earlier for n in week] + week_totals(rows, True) + week_totals(rows)


def calendar_card(days, monday, sample, zone, zh=False, theme="classic"):
    """One column per week. Only aggregate counts, dates and the UTC offset leave the machine."""
    start, end = monday - (DAYS - 7) * DAY, monday + 6 * DAY
    weeks = [sum(days[i:i + 7]) for i in range(0, DAYS, 7)]
    total, active, peak = sum(days), sum(map(bool, days)), max(days)
    run = streak = 0
    for count in days:
        run = run + 1 if count else 0
        streak = max(streak, run)
    title = ("Demo · " if sample else "") + f"Git Weekcard · {start} to {end} {zone}"
    desc = f"{total} commits in {active} active days. Longest streak in 12 weeks, {streak} days."
    if zh:
        title = ("示例 · " if sample else "") + f"Git 周历 · {start} 至 {end} {zone}"
        desc = f"12 周共 {total} 次提交，{active} 个活跃日。最长连续提交 {streak} 天。"
    svg, text, rect, ink, muted = card_frame(title, desc, start, end, zone, sample, zh, theme)
    shades = (("#f3e9e3", "#f5d0c2", "#ed998b", "#b9385f", "#852147") if theme == "storybook" else
              ("#ebebf3", "#d8d3fc", "#a8a2f3", "#6151c5", "#42318c"))
    text(44, 145, "12 周日历" if zh else "12 weeks", 23, shades[4], 700)
    text(39, 224, f"{total:,}", max(11, min(86, 296 // len(f"{total:,}"))), weight=750)
    text(44, 261, "次提交" if zh else ("commit" if total == 1 else "commits"), 24, muted)
    text(44, 320, f"{active} 个活跃日" if zh else f"{active} active day{'' if active == 1 else 's'}", 20)
    text(44, 357, f"最长连续 {streak} 天" if zh else f"Best streak · {streak}d", 19)
    for d, label in enumerate(WEEKDAYS_ZH if zh else WEEKDAYS):
        text(279, 163 + 32 * d, label, 15, muted, anchor="end")
    text(279, 391, "合计" if zh else "Sum", 15, muted, 700, "end")
    for i, subtotal in enumerate(weeks):
        x, first = 319 + 52 * i, start + 7 * i * DAY
        text(x, 129, f"{first.month}/{first.day}", 14, muted, 600, "middle")
        for d in range(7):
            value, current = days[i * 7 + d], first + d * DAY
            y = 157 + d * 32
            level = (4 * value + peak - 1) // peak if peak else 0
            hint = f"{current} · {value}" + (" 次提交" if zh else (" commit" if value == 1 else " commits"))
            svg.append(f'<g data-date="{current}" data-count="{value}"><title>{hint}</title>')
            rect(x - 23, y - 14, 46, 28, 6, shades[level])
            if value:
                text(x, y + 5, value, min(16, max(8, 61 // len(str(value)))),
                     "#fff" if level >= 3 else ink, 650, "middle")
            svg.append("</g>")
        text(x, 391, subtotal, min(16, max(8, 64 // len(str(subtotal)))), ink, 700, "middle")
    if peak:
        best = start + days.index(peak) * DAY
        highlight = (f"单日最多  ·  {best}  ·  {peak:,} 次" if zh else
                     f"Peak day  ·  {best}  ·  {peak:,} commit{'' if peak == 1 else 's'}")
    else:
        highlight = "这 12 周没有匹配的提交" if zh else "No matching commits in these 12 weeks"
    text(44, 464, highlight, 17, muted)
    text(733, 464, "少" if zh else "Less", 15, muted, anchor="end")
    for i, shade in enumerate(shades):
        rect(747 + i * 25, 448, 20, 20, 4, shade)
    text(882, 464, "多" if zh else "More", 15, muted)
    return "\n".join(svg + ["</g>", "</svg>", ""])


def export(outputs, force, quiet=False):
    paths = set()
    for path, (suffix, _) in outputs:
        if path.suffix.casefold() != suffix or not path.parent.is_dir():
            raise ValueError(f"Expected a {suffix} file in an existing directory: {path}")
        if path.resolve() in paths or path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Invalid or repeated output: {path}")
        if path.exists() and not force:
            raise ValueError(f"File exists: {path}. Use --force to replace it.")
        paths.add(path.resolve())
    for path, (_, content) in outputs:
        with path.open("w" if force else "x", encoding="utf-8", newline="\n") as file:
            file.write(content)
        if not quiet:
            print(f"Wrote {path}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version="git-weekcard " + VERSION)
    p.add_argument("root", nargs="?", type=Path, help="working tree or parent folder (default: .)")
    dates = p.add_mutually_exclusive_group()
    dates.add_argument("--week", type=date.fromisoformat, metavar="YYYY-MM-DD", help="any date in the selected week")
    dates.add_argument("--last-week", action="store_true", help="previous complete Monday–Sunday week")
    dates.add_argument("--demo", action="store_true", help="use fictional data, without reading Git")
    p.add_argument("--offset", type=offset, default=UTC, metavar="+HH:MM", help="fixed offset for the week (default: UTC)")
    authors = p.add_mutually_exclusive_group()
    authors.add_argument("--email", action="append", default=[], help="exact author email, repeatable")
    authors.add_argument("--all-authors", action="store_true", help="include everyone instead of Git user.email")
    p.add_argument("--card", type=Path, metavar="FILE.svg", help="share card (week.svg if no outputs specified)")
    p.add_argument("--calendar", type=Path, metavar="FILE.svg", help="12-week calendar ending on the selected Sunday")
    p.add_argument("--compare", action="store_true", help="compare daily counts to the preceding Monday–Sunday week in cards and notes")
    p.add_argument("--theme", choices=["classic", "storybook"], default="classic", help="color palette for the SVG card")
    p.add_argument("--notes", type=Path, metavar="FILE.md", help="private Markdown with commit subjects and IDs")
    p.add_argument("--metro", type=Path, metavar="FILE.json", help="GitMetro counts for the selected calendar year")
    p.add_argument("--metro-link", action="store_true", help="print a GitMetro link containing monthly counts, no names")
    p.add_argument("--lang", choices=["en", "zh"], default="en", help="card and notes language (default: en)")
    p.add_argument("--group-by", choices=["project", "day"], default="project", help="group private notes (default: project)")
    p.add_argument("--force", action="store_true", help="replace existing output files")
    args = p.parse_args(argv)
    if args.demo and (args.root or args.email or args.all_authors):
        p.error("--demo uses fictional data only. Omit directories and author filters.")
    if args.group_by == "day" and not args.notes:
        p.error("--group-by day requires --notes FILE.md")
    annual = bool(args.metro or args.metro_link)
    zh = args.lang == "zh"
    if not (args.notes or annual or args.card or args.calendar):
        args.card = Path("week.svg")
    if args.compare and not (args.notes or args.card):
        p.error("--compare needs a weekly output. Add --card or --notes.")
    selected = DEMO if args.demo else args.week or datetime.now(args.offset).date() - 7 * DAY * args.last_week
    if not 1970 <= selected.year <= 9998:
        p.error("Choose a year from 1970 to 9998.")
    if annual and not 2008 <= selected.year <= datetime.now(UTC).year:
        p.error("GitMetro supports years from 2008 through the current UTC year.")
    monday = selected - selected.weekday() * DAY
    try:
        rows = demo() if args.demo else collect(args.root or Path("."), monday, selected.year,
                                                args.email, args.all_authors, args.notes, annual, args.offset, args.compare,
                                                bool(args.calendar))
        rows.sort(key=lambda r: -sum(r.days))
        if not sum(sum(r.days) for r in rows) and (args.card or args.notes):
            print("No matches this week. Check --week and --email.", file=sys.stderr)
        outputs = []
        if args.card:
            outputs.append((args.card, (".svg", card(rows, monday, args.demo, args.offset, zh, args.theme, args.compare))))
        if args.calendar:
            days = calendar_totals(rows, args.demo)
            if not any(days):
                print("No matches in 12 weeks. Check --week and --email.", file=sys.stderr)
            calendar = calendar_card(days, monday, args.demo, args.offset, zh, args.theme)
            outputs.append((args.calendar, (".svg", calendar)))
        if args.notes:
            notes = markdown(rows, monday, args.demo, args.offset, zh, args.group_by == "day", args.compare)
            outputs.append((args.notes, (".md", notes)))
        if annual:
            data = snapshot(rows, selected.year, args.demo)
        if args.metro:
            outputs.append((args.metro, (".json", json.dumps(data, indent=2) + "\n")))
        export(outputs, args.force, quiet=args.metro_link)
        if args.metro_link:
            print(metro_link(data))
    except (OSError, ValueError, sp.CalledProcessError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
