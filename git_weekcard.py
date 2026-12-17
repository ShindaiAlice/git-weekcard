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

VERSION = "0.1.0"
UTC = timezone.utc
DAY = timedelta(days=1)
DEMO = date(2025, 11, 3)
COLORS = ("#6853e9", "#21b695", "#ff845b", "#edb333", "#8993aa")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass
class Activity:
    name: str
    days: list[int] = field(default_factory=lambda: [0] * 7)
    months: list[int] = field(default_factory=lambda: [0] * 12)
    notes: list[tuple[int, str, str]] = field(default_factory=list)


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


def collect(root, monday, year, emails, all_authors, notes, metro, zone):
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
                if not (0 <= day < 7 or annual) or sha in seen:
                    continue
                if not all_authors and author.decode("utf-8", "replace").casefold() not in wanted:
                    continue
                seen.add(sha)
                if annual:
                    row.months[datetime.fromtimestamp(stamp, UTC).month - 1] += 1
                if 0 <= day < 7:
                    row.days[day] += 1
                    if notes:
                        row.notes.append((stamp, sha[:10].decode(), subject[0].decode("utf-8", "replace")))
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
    rows = []
    for i, (name, days, months, titles) in enumerate(samples):
        row = Activity(name, days, months)
        for d, count in enumerate(days):
            for n in range(count):
                key = i * 100 + d * 10 + n
                title = titles[len(row.notes) % 3]
                row.notes.append((d * 10 + n, f"{(key + 1) * 2654435761:010x}", f"{title} (#{key + 1})"))
        rows.append(row)
    return rows


def alias(number):
    return f"project-{number:02}"


def snapshot(rows, year, sample):
    annual = sorted((r for r in rows if sum(r.months)), key=lambda r: -sum(r.months))
    if not annual:
        raise ValueError(f"No matching commits in {year}. Omit --metro or check the year and author.")
    if any(max(r.months) > 1_000_000 for r in annual[:5]):
        raise ValueError("Monthly count exceeds GitMetro's limit.")
    data = dict(version=1, user="local", year=year, partial=len(annual) > 5, demo=sample,
                lines=[dict(repo="local/" + alias(i), counts=row.months)
                       for i, row in enumerate(annual[:5], 1)])
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def literal(text):
    text = "".join(c if c.isprintable() else " " for c in text).strip() or "(empty)"
    fence = "`" * (max(map(len, re.findall(r"`+", text)), default=0) + 1)
    return f"{fence} {text} {fence}"


def markdown(rows, monday, sample, zone):
    result = [f"# Git week · {monday} – {monday + 6 * DAY} {zone}", "",
              "> Private notes · Includes folder names, commit subjects and short IDs.", ""]
    if sample:
        result.extend(["> Fictional demo data.", ""])
    active = [r for r in rows if sum(r.days)]
    names = Counter(r.name for r in active)
    for i, row in enumerate(active, 1):
        name = literal(row.name) + (f" ({alias(i)})" if names[row.name] > 1 else "")
        result.extend([f"## {name} · {sum(row.days)}", ""])
        for _, sha, title in sorted(row.notes):
            result.append(f"- {literal(title)} · `{sha}`")
        result.append("")
    if not active:
        result.append("No matching commits this week.")
    return "\n".join(result).rstrip() + "\n"

def card(rows, monday, sample, zone):
    """Draw only counts, dates and rank labels. No Git strings enter this function's output."""
    active = [r.days for r in rows if sum(r.days)]
    groups = active[:4]
    labels = [alias(i + 1) for i in range(len(groups))]
    if len(active) > 4:
        groups.append(list(map(sum, zip(*active[4:]))))
        labels.append("others")
    days = list(map(sum, zip(*active))) if active else [0] * 7
    total, high = sum(days), max(days) or 1
    title = ("Demo · " if sample else "") + f"Git Weekcard · {monday} to {monday + 6 * DAY} {zone}"
    details = ", ".join(f"{d} {v}" for d, v in zip(WEEKDAYS, days))
    ink, muted = "#1b253e", "#59657a"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 508" width="960" height="508" '
           'role="img" aria-labelledby="title desc">',
           f'<title id="title">{title}</title>',
           f'<desc id="desc">{total} commits across {len(active)} projects. {details}.</desc>',
           '<rect x="1" y="1" width="958" height="506" rx="29" fill="#fbfaf6" stroke="#dedfdc" stroke-width="2"/>',
           '<g font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif">']

    def text(x, y, content, size=18, color=ink, weight=600, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{content}</text>')

    def rect(x, y, w, h, radius, fill):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>')

    rect(38, 28, 42, 42, 12, ink)
    for i, h in enumerate((13, 24, 18)):
        rect(47 + i * 9, 61 - h, 6, h, 3, ("#a89aff", "#54d8b8", "#ffa17e")[i])
    text(94, 58, "Git Weekcard", 26, weight=750)
    if sample:
        rect(274, 34, 74, 29, 14, "#eae6fd")
        text(311, 54, "DEMO", 14, COLORS[0], 700, "middle")
    text(920, 56, f"{monday}  –  {monday + 6 * DAY}   {zone}", 19, muted, 500, "end")
    rect(40, 96, 880, 2, 1, "#e3e5e4")
    rect(40, 408, 880, 2, 1, "#e3e5e4")
    text(38, 231, f"{total:,}", min(114, 346 // len(f"{total:,}")), weight=750)
    text(43, 269, "commit" if total == 1 else "commits", 27, muted)
    for y, count, noun in [(327, sum(map(bool, days)), "active day"), (365, len(active), "project")]:
        text(44, y, f"{count}  {noun}{'' if count == 1 else 's'}", 21)
    for d, value in enumerate(days):
        x = 311 + d * 94
        rect(x - 31, 160, 62, 188, 11, "#edeef0")
        y = 348
        segments = [(COLORS[i], g[d]) for i, g in enumerate(groups) if g[d]]
        height = max(round(188 * value / high), len(segments) * 6)
        free = height - len(segments) * 6
        before = 0
        for color, n in segments:
            size = 4 + round(free * (before + n) / value) - round(free * before / value)
            before += n
            y -= size
            rect(x - 31, y, 62, size, min(10, size // 2), color)
            y -= 2
        text(x, 334 - height, f"{value:,}", 19 if value < 10000 else 13, ink, 700, "middle")
        text(x, 381, WEEKDAYS[d], 17, muted, 600, "middle")
    for i, group in enumerate(groups):
        x = 40 + 880 // max(len(groups), 3) * i
        rect(x, 451, 15, 15, 5, COLORS[i])
        text(x + 23, 465, labels[i], 16, muted)
        text(x + 116, 465, f"{sum(group):,}", 17 if sum(group) < 10000 else 12, weight=700)
    if not active:
        text(40, 465, "No matching commits this week", 18, muted)
    return "\n".join(svg + ["</g>", "</svg>", ""])


def export(outputs, force):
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
        print(f"Wrote {path}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version="git-weekcard " + VERSION)
    p.add_argument("root", nargs="?", type=Path, help="working tree or parent folder (default: .)")
    dates = p.add_mutually_exclusive_group()
    dates.add_argument("--week", type=date.fromisoformat, metavar="YYYY-MM-DD", help="any date in the week (UTC)")
    dates.add_argument("--last-week", action="store_true", help="previous complete Monday–Sunday week")
    dates.add_argument("--demo", action="store_true", help="use fictional data, without reading Git")
    p.add_argument("--offset", type=offset, default=UTC, metavar="+HH:MM", help="fixed offset for the week (default: UTC)")
    authors = p.add_mutually_exclusive_group()
    authors.add_argument("--email", action="append", default=[], help="exact author email, repeatable")
    authors.add_argument("--all-authors", action="store_true", help="include everyone instead of Git user.email")
    p.add_argument("--card", type=Path, metavar="FILE.svg", help="share card (week.svg if no outputs specified)")
    p.add_argument("--notes", type=Path, metavar="FILE.md", help="private Markdown with commit subjects and IDs")
    p.add_argument("--metro", type=Path, metavar="FILE.json", help="GitMetro counts for the selected calendar year")
    p.add_argument("--force", action="store_true", help="replace existing output files")
    args = p.parse_args(argv)
    if args.demo and (args.root or args.email or args.all_authors):
        p.error("--demo uses fictional data only. Omit directories and author filters.")
    if not (args.notes or args.metro or args.card):
        args.card = Path("week.svg")
    selected = DEMO if args.demo else args.week or datetime.now(args.offset).date() - 7 * DAY * args.last_week
    if not 1970 <= selected.year <= 9998:
        p.error("Choose a year from 1970 to 9998.")
    if args.metro and not 2008 <= selected.year <= datetime.now(UTC).year:
        p.error("GitMetro supports years from 2008 through the current UTC year.")
    monday = selected - selected.weekday() * DAY
    try:
        rows = demo() if args.demo else collect(args.root or Path("."), monday, selected.year,
                                                args.email, args.all_authors, args.notes, args.metro, args.offset)
        rows.sort(key=lambda r: -sum(r.days))
        if not sum(sum(r.days) for r in rows) and (args.card or args.notes):
            print("No matches this week. Check --week and --email.", file=sys.stderr)
        outputs = []
        if args.card:
            outputs.append((args.card, (".svg", card(rows, monday, args.demo, args.offset))))
        if args.notes:
            outputs.append((args.notes, (".md", markdown(rows, monday, args.demo, args.offset))))
        if args.metro:
            outputs.append((args.metro, (".json", snapshot(rows, selected.year, args.demo))))
        export(outputs, args.force)
    except (OSError, ValueError, sp.CalledProcessError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
