"""Run with python -m unittest -v. All Git data lives in a temporary folder."""
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from base64 import b64encode
from pathlib import Path
from zipfile import ZipFile

import git_weekcard as tool
from scripts.build_preview import build


HERE = Path(__file__).resolve().parent
EMAIL = "mira@example.invalid"


class WeekcardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.root = self.work / "work"
        self.root.mkdir()
        self.env = dict(tool.git_env(), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_COUNT="0", PYTHONUTF8="1",
                        GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL=EMAIL)
        self.svg = self.work / "week.svg"
        self.md = self.work / "private.md"
        self.json = self.work / "metro.json"

    def run_tool(self, *params, fail=False):
        proc = sp.run([sys.executable, str(HERE / "git_weekcard.py"), *map(str, params)],
                      cwd=self.work, env=self.env, capture_output=True, encoding="utf-8", timeout=20)
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.stdout = proc.stdout
        return proc.stderr

    def git(self, repo, *params, **extra):
        proc = sp.run(["git", "-C", str(repo), *params], env={**self.env, **extra},
                      capture_output=True, encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def repo(self, name="内部 项目", email=EMAIL):
        repo = self.root / name
        repo.mkdir(parents=True)
        self.git(repo, "init", "-b", "main")
        if email:
            self.git(repo, "config", "user.email", email)
        return repo

    def commit(self, repo, title="Secret", date="2025-01-01T01:02:03Z", author=EMAIL):
        self.git(repo, "commit", "-m", title, "--allow-empty",
                 GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE="2022-01-01T00:00:00Z", GIT_AUTHOR_EMAIL=author)
        return self.git(repo, "rev-parse", "HEAD")[:10]

    def test_demo_is_reproducible_without_git(self):
        self.env["PATH"] = str(self.root)
        self.run_tool("--demo", "--card", self.svg, "--notes", self.md, "--metro", self.json)
        for path, fixture in [(self.svg, "week.svg"), (self.md, "weekly.md"), (self.json, "metro.json")]:
            self.assertEqual(path.read_text("utf8"), (HERE / "examples" / fixture).read_text("utf8"))
        self.assertTrue(json.loads(self.json.read_text("utf8"))["demo"])
        ET.parse(self.svg)

    def test_share_outputs_do_not_contain_git_strings(self):
        repo = self.repo()
        title = "机密 ``<script> [link](file:///hidden)`"
        sha = self.commit(repo, title)
        self.commit(repo, "Not mine", author="other@example.invalid")
        self.run_tool(self.root, "--week", "2025-01-02", "--card", self.svg, "--notes", self.md, "--metro", self.json)
        md = self.md.read_text("utf8")
        self.assertIn("``` " + title + " ```", md)
        self.assertIn(sha, md)
        self.assertIn(repo.name, md)
        self.assertNotIn("Not mine", md)
        for path in [self.svg, self.json]:
            for item in ["机密", EMAIL, repo.name, "Not mine", sha, "file://", "script", str(self.work)]:
                self.assertNotIn(item, path.read_text("utf8"))
        self.assertIn("Wed 1", ET.parse(self.svg).findtext("{http://www.w3.org/2000/svg}desc"))
        self.assertEqual(json.loads(self.json.read_text("utf8"))["lines"][0]["counts"], [1] + [0] * 11)

    def test_repeated_email_filter_and_all_authors(self):
        repo = self.repo(email=None)
        self.commit(repo)
        self.commit(repo, "Other", author="team@example.invalid")
        self.commit(repo, "Third", author="bot@example.invalid")
        base = [self.root, "--week", "2025-01-01", "--notes", self.md]
        self.assertIn("--email", self.run_tool(*base, fail=True))
        self.run_tool(*base, "--email", EMAIL.upper(), "--email", "team@example.invalid")
        self.assertIn("Other", self.md.read_text("utf8"))
        self.assertNotIn("Third", self.md.read_text("utf8"))
        self.run_tool(*base, "--force", "--all-authors")
        self.assertIn("Third", self.md.read_text("utf8"))
        self.assertFalse(self.svg.exists())

    def test_all_branches_detached_head_clones_and_worktrees(self):
        repo = self.repo("original")
        self.commit(repo, "Base")
        self.git(repo, "switch", "-c", "topic")
        self.commit(repo, "Topic")
        self.git(repo, "switch", "main")
        self.git(repo, "clone", ".", str(self.root / "mirror"))
        self.git(repo, "worktree", "add", "--detach", str(self.root / "sibling"))
        self.commit(self.root / "sibling", "Detached")
        self.git(repo, "switch", "-c", "branch")
        self.commit(repo, "Third")
        self.git(repo, "switch", "main")
        self.git(repo, "merge", "--no-ff", "branch", "-m", "Merge noise",
                 GIT_AUTHOR_DATE="2025-01-01T00:00:00Z", GIT_AUTHOR_EMAIL=EMAIL)
        self.run_tool(self.root, "--week", "2025-01-01", "--notes", self.md, "--all-authors")
        text = self.md.read_text("utf8")
        for title in ("Base", "Topic", "Detached", "Third"):
            self.assertEqual(text.count(title), 1)
        self.assertNotIn("Merge noise", text)

    def test_utc_year_is_independent_of_week_and_offset(self):
        repo = self.repo()
        self.commit(repo, "Old", "2024-12-30T00:01:00+08:00")
        self.commit(repo, "New", "2025-01-01T01:00:00+08:00")
        self.commit(repo, "Later", "2025-01-06T00:00:00+08:00")
        self.run_tool(self.root, "--week", "2025-01-01", "--offset", "+08:00", "--notes", self.md,
                      "--metro", self.json)
        md = self.md.read_text("utf8")
        for expected in ["Old", "New", "2024-12-30 – 2025-01-05 UTC+08:00"]:
            self.assertIn(expected, md)
        self.assertNotIn("Later", md)
        self.assertEqual(json.loads(self.json.read_text("utf8"))["lines"][0]["counts"][0], 1)
        self.run_tool(self.root, "--week", "2025-01-01", "--offset=-05:00", "--notes", self.md, "--force")
        md = self.md.read_text("utf8")
        self.assertIn("Later", md)
        self.assertNotIn("Old", md)

    def test_six_projects_and_duplicate_basenames(self):
        for i in range(6):
            self.commit(self.repo(f"team-{i}/app"), f"Work {i}")
        self.run_tool(self.root, "--week", "2025-01-05", "--notes", self.md, "--card", self.svg, "--metro", self.json)
        self.assertIn("others", self.svg.read_text("utf8"))
        self.assertIn("project-06", self.md.read_text("utf8"))
        data = json.loads(self.json.read_text("utf8"))
        self.assertEqual(len(data["lines"]), 5)
        self.assertTrue(data["partial"])

    def test_no_matches_or_repositories(self):
        self.assertIn("No Git", self.run_tool(self.root, fail=True))
        self.repo(email=None)
        self.commit(self.repo("node_modules/ignored"))
        warning = self.run_tool(self.root, "--week", "2025-01-01")
        self.assertIn("No matches", warning)
        self.assertIn("No matching commits", self.svg.read_text("utf8"))
        self.run_tool(self.root, "--week", "2025-01-01", "--metro", self.json, "--notes", self.md, fail=True)
        self.assertFalse(self.md.exists())

    def test_chinese_daily_report_matches_demo_and_link_is_the_only_stdout(self):
        self.env["PATH"] = str(self.root)
        self.run_tool("--demo", "--lang", "zh", "--group-by", "day", "--card", self.svg,
                      "--notes", self.md, "--metro-link", "--metro", self.json)
        for path, fixture in [(self.svg, "week.zh-CN.svg"), (self.md, "daily.zh-CN.md")]:
            self.assertEqual(path.read_text("utf8"), (HERE / "examples" / fixture).read_text("utf8"))
        self.assertEqual(len(self.stdout.splitlines()), 1)
        self.assertTrue(self.stdout.startswith("https://shindaialice.github.io/GitMetro/#map=1.2025.night.3."))
        counts = [list(map(int, line.split("-"))) for line in self.stdout.strip().split(".night.3.")[1].split(".")]
        self.assertEqual(counts, [line["counts"] for line in json.loads(self.json.read_text("utf8"))["lines"]])
        self.assertIn("周五 13", ET.parse(self.svg).findtext("{http://www.w3.org/2000/svg}desc"))
        self.assertIn("## 2025-11-07 · 周五 · 13", self.md.read_text("utf8"))

    def test_local_midnight_and_year_boundary_in_daily_notes(self):
        left, right = self.repo("front/app"), self.repo("other/app")
        self.commit(left, "Before", "2024-12-31T15:59:59Z")
        self.commit(left, "Later", "2024-12-31T16:10:00Z")
        self.commit(right, "Midnight", "2024-12-31T16:00:00Z")
        self.run_tool(self.root, "--week", "2025-01-01", "--offset", "+08:00",
                      "--notes", self.md, "--group-by", "day", "--lang", "zh")
        text = self.md.read_text("utf8")
        self.assertIn("## 2024-12-31 · 周二 · 1", text)
        self.assertIn("## 2025-01-01 · 周三 · 2", text)
        self.assertTrue(text.index("Before") < text.index("Midnight") < text.index("Later"))
        self.assertIn("project-01", text)
        self.assertIn("project-02", text)
        self.assertEqual(text.count("\n## "), 2)
        self.assertNotIn(str(self.root), text)
        self.assertFalse(self.svg.exists())

    def test_metro_link_without_files_only_exposes_top_five_counts(self):
        for i in range(6):
            self.commit(self.repo(f"private-{i}"), f"internal task {i}")
        self.run_tool(self.root, "--week", "2025-01-03", "--metro-link")
        self.assertEqual(self.stdout.strip(), "https://shindaialice.github.io/GitMetro/#map=1.2025.night.5."
                         + ".".join(["1-0-0-0-0-0-0-0-0-0-0-0"] * 5))
        self.assertFalse(self.svg.exists())
        self.assertEqual(list(self.work.iterdir()), [self.root])
        self.run_tool(self.root, "--week", "2024-01-03", "--metro-link", fail=True)
        self.assertEqual(self.stdout, "")

    def test_daily_notes_need_explicit_destination_and_keep_subjects_quoted(self):
        self.run_tool("--demo", "--group-by", "day", fail=True)
        self.assertFalse(self.svg.exists())
        self.commit(self.repo("private"), "`<unsafe>`")
        self.run_tool(self.root, "--week", "2025-01-01", "--notes", self.md, "--group-by", "day")
        self.assertIn("## 2025-01-01 · Wed · 1", self.md.read_text("utf8"))
        self.assertIn("`` `<unsafe>` ``", self.md.read_text("utf8"))
        self.run_tool("--demo", "--notes", self.md, "--metro-link", fail=True)
        self.assertEqual(self.stdout, "")

    def test_storybook_palette_keeps_the_same_counts_and_has_no_external_resources(self):
        for lang, suffix in [("en", ""), ("zh", ".zh-CN")]:
            self.run_tool("--demo", "--lang", lang, "--theme", "storybook", "--card", self.svg, "--force")
            themed = self.svg.read_text("utf8")
            self.assertEqual(themed, (HERE / "examples" / f"storybook{suffix}.svg").read_text("utf8"))
            original = ET.parse(HERE / "examples" / f"week{suffix}.svg").getroot()
            self.assertEqual([s for s in ET.fromstring(themed).itertext() if s.strip()],
                             [s for s in original.itertext() if s.strip()])
            self.assertNotIn("href=", themed)
            self.assertNotIn("orchard", themed)
        self.run_tool("--theme", "bad", "--demo", fail=True)

    def test_offline_preview_bundles_the_published_script_and_localized_downloads(self):
        target = self.work / "preview.zip"
        build(target)
        with ZipFile(target) as archive:
            script = archive.read("git_weekcard.py")
            self.assertEqual(script, (HERE / "git_weekcard.py").read_bytes())
            for page, suffix, note in [("index.html", "", "weekly.md"), ("zh.html", ".zh-CN", "daily.zh-CN.md")]:
                html = archive.read(page)
                self.assertIn(b64encode(script), html)
                self.assertIn(b'src="data:image/webp;base64,', html)
                for filename in (f"week{suffix}.svg", f"storybook{suffix}.svg", note,
                                 f"calendar{suffix}.svg", f"calendar-storybook{suffix}.svg",
                                 f"week-compare{suffix}.svg", f"storybook-compare{suffix}.svg",
                                 note.replace(suffix + ".md", "-compare" + suffix + ".md")):
                    self.assertIn(b64encode((HERE / "examples" / filename).read_bytes()), html)

    def test_compare_demo_and_offline_examples_are_exact(self):
        self.env["PATH"] = str(self.root)
        for lang, suffix, note in [("en", "", "weekly"), ("zh", ".zh-CN", "daily")]:
            for theme, label in [("classic", "week"), ("storybook", "storybook")]:
                self.run_tool("--demo", "--compare", "--lang", lang, "--theme", theme,
                              "--card", self.svg, "--notes", self.md, "--force",
                              "--group-by", "project" if lang == "en" else "day")
                for path, filename in [(self.svg, f"{label}-compare{suffix}.svg"),
                                       (self.md, f"{note}-compare{suffix}.md")]:
                    self.assertEqual(path.read_bytes().replace(b"\r\n", b"\n"),
                                     (HERE / "examples" / filename).read_bytes().replace(b"\r\n", b"\n"))
                self.assertIn("2025-10-27", ET.parse(self.svg).findtext("{http://www.w3.org/2000/svg}desc"))
                self.assertIn("+12", self.md.read_text("utf8"))
        self.run_tool("--demo", "--compare", "--metro-link", fail=True)

    def test_compare_week_boundaries_privacy_and_year_do_not_mix(self):
        repo = self.repo()
        # Selected Monday 2025-01-06 starts Sunday at 16:00 UTC.
        self.commit(repo, "Older", "2024-12-29T15:59:59Z")
        old = self.commit(repo, "Previous Monday", "2024-12-29T16:00:00Z")
        self.commit(repo, "Previous Sunday", "2025-01-05T15:59:59Z")
        self.commit(repo, "Other author", "2025-01-04T16:00:00Z", "other@example.invalid")
        new = self.commit(repo, "Selected Monday", "2025-01-05T16:00:00Z")
        self.commit(repo, "Following week", "2025-01-12T16:00:00Z")
        self.git(self.root, "clone", str(repo), "second-copy")
        self.run_tool(self.root, "--week", "2025-01-06", "--compare", "--offset", "+08:00",
                      "--email", EMAIL, "--card", self.svg, "--notes", self.md, "--metro", self.json)
        svg = self.svg.read_text("utf8")
        report = self.md.read_text("utf8")
        self.assertIn("| 2025-01-06 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |", report)
        self.assertIn("| 2024-12-30 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |", report)
        self.assertIn("| Change | 0 | 0 | 0 | 0 | 0 | 0 | -1 | -1 |", report)
        self.assertIn("Selected Monday", report)
        for private in [old, "Previous Monday", "Previous Sunday", "Older", "Other author", "Following week"]:
            self.assertNotIn(private, report)
        for private in [repo.name, old, new, EMAIL, "Selected Monday", "Previous Monday"]:
            self.assertNotIn(private, svg)
        self.assertIn("Change -1", svg)
        self.assertEqual(json.loads(self.json.read_text("utf8"))["lines"][0]["counts"], [3] + [0] * 11)

    def test_compare_empty_periods_and_prior_only_projects(self):
        repo = self.repo()
        self.commit(repo, "Earlier", "2025-01-01T00:00:00Z")
        for week, delta in [("2025-01-01", "+1"), ("2025-01-08", "-1"), ("2025-01-15", "0")]:
            self.run_tool(self.root, "--week", week, "--compare", "--force", "--notes", self.md, "--card", self.svg)
            svg = ET.parse(self.svg)
            desc = svg.findtext("{http://www.w3.org/2000/svg}desc")
            self.assertIn("Change " + delta + ".", desc)
            if delta != "+1":
                self.assertNotIn("Earlier", self.md.read_text("utf8"))
                self.assertIn("0 commits across 0 projects", desc)
        self.assertIn("File exists", self.run_tool("--demo", "--compare", fail=True))
        self.run_tool("--demo", "--compare", "--force")
        self.assertIn("Change +12", (self.work / "week.svg").read_text("utf8"))

    def test_calendar_examples_share_both_weekly_totals(self):
        self.env["PATH"] = str(self.root)
        for lang, suffix in [("zh", ".zh-CN"), ("en", "")]:
            for theme, stem in [("storybook", "calendar-storybook"), ("classic", "calendar")]:
                self.run_tool("--demo", "--lang", lang, "--theme", theme, "--calendar", self.svg, "--force")
                self.assertEqual(self.svg.read_text("utf8"), (HERE / "examples" / f"{stem}{suffix}.svg").read_text("utf8"))
                root = ET.parse(self.svg).getroot()
                cells = root.findall(".//*[@data-date]")
                self.assertEqual(len(cells), 84)
                counts = [int(c.get("data-count")) for c in cells]
                self.assertEqual((sum(counts), sum(counts[-14:-7]), sum(counts[-7:])), (155, 35, 47))
                self.assertEqual(sum(bool(n) for n in counts), 49)
                lines = json.loads((HERE / "examples/metro.json").read_text("utf8"))["lines"]
                for month in (9, 10):  # Entire months within the demo's 12 weeks.
                    daily = sum(n for cell, n in zip(cells, counts)
                                if cell.get("data-date").startswith(f"2025-{month:02d}-"))
                    self.assertEqual(daily, sum(line["counts"][month - 1] for line in lines))
                self.assertIn("13", root.findtext("{http://www.w3.org/2000/svg}desc"))
                self.assertTrue(all("href" not in key for node in root.iter() for key in node.attrib))

    def test_calendar_year_boundary_timezone_clone_dedup_and_private_notes(self):
        repo = self.repo()
        self.commit(repo, "Too old", "2024-10-13T15:59:59Z")
        self.commit(repo, "First day", "2024-10-13T16:00:00Z")
        self.commit(repo, "Prior Sunday", "2024-12-29T15:59:59Z")
        self.commit(repo, "Monday", "2024-12-29T16:00:00Z")
        self.commit(repo, "New Year", "2024-12-31T16:00:00Z")
        self.commit(repo, "Other person", "2025-01-02T00:00:00Z", "other@example.invalid")
        self.commit(repo, "Sunday", "2025-01-05T15:59:59Z")
        self.commit(repo, "Too late", "2025-01-05T16:00:00Z")
        self.git(self.root, "clone", str(repo), "mirror")
        target = self.work / "calendar.svg"
        self.run_tool(self.root, "--calendar", target, "--week", "2025-01-03", "--offset", "+08:00",
                      "--email", EMAIL, "--notes", self.md, "--card", self.svg, "--compare", "--metro", self.json)
        root = ET.parse(target).getroot()
        by_date = {e.get("data-date"):int(e.get("data-count")) for e in root.findall(".//*[@data-date]")}
        self.assertEqual(len(by_date), 84)
        days = ["2024-10-14", "2024-12-29", "2024-12-30", "2025-01-01", "2025-01-05"]
        self.assertEqual({d:v for d,v in by_date.items() if v}, dict.fromkeys(days, 1))
        self.assertIn("Best streak · 2d", target.read_text("utf8"))
        self.assertIn("3 commits", self.svg.read_text("utf8"))
        self.assertIn("New Year", self.md.read_text("utf8"))
        self.assertNotIn("First day", self.md.read_text("utf8"))
        self.assertEqual(json.loads(self.json.read_text("utf8"))["lines"][0]["counts"][0], 2)
        for value in [EMAIL, repo.name, "New Year", "mirror", "First day", str(repo)]:
            self.assertNotIn(value, target.read_text("utf8"))

    def test_empty_calendar_only_and_preflight(self):
        self.repo()
        target = self.work / "history.svg"
        self.run_tool(self.root, "--week", "2024-02-29", "--calendar", target)
        self.assertFalse(self.svg.exists())
        self.assertIn("No matching commits", target.read_text("utf8"))
        self.assertIn("2024-02-29", target.read_text("utf8"))
        self.run_tool("--demo", "--card", self.svg, "--calendar", target, fail=True)
        self.assertFalse(self.svg.exists())
        self.run_tool("--demo", "--card", self.svg, "--calendar", self.svg, "--force", fail=True)
        self.run_tool("--demo", "--calendar", self.md, fail=True)
        self.run_tool("--demo", "--calendar", self.svg, "--compare", fail=True)
        self.assertFalse(self.svg.exists())

    def test_preflight_and_overwrite(self):
        self.md.write_text("keep me", "utf8")
        self.run_tool("--demo", "--card", self.svg, "--notes", self.md, fail=True)
        self.assertFalse(self.svg.exists())
        self.assertEqual(self.md.read_text("utf8"), "keep me")
        self.run_tool("--demo", "--notes", self.svg, "--force", fail=True)
        self.run_tool("--demo", "--offset", "+24:15", fail=True)
        self.run_tool("--demo", "--notes", self.md, "--force")
        self.assertNotIn("keep me", self.md.read_text("utf8"))


if __name__ == "__main__":
    unittest.main()
