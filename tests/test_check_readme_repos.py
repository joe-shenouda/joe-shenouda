"""Unit tests for scripts/check_readme_repos.py and profile README coverage."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_readme_repos as crr  # noqa: E402

ALL_PUBLIC_REPOS = [
    "agent-airlock",
    "IPTV-Viewer",
    "kestrelvault",
    "awesome-cyber-skills",
    "evtxlens",
    "ferrohttp",
    "defenderskills",
    "diffscope",
    "agent-ctxtop",
    "cistep",
    "cloudchef",
    "Windows-Security-Checks",
    "pg-migration-skill",
    "TerraNova",
    "joe-shenouda.github.io",
    "clawdbot-moltbot-openclaw-detector",
    "osint-tools",
    "dots",
    "proxy-scraper",
    "Secure-Password-Generator",
    "Venice-API-Image-Generator2",
    "Interactive-Desktop-Environment",
    "infinite-minecraft-html",
    "joe-shenouda",
]


class CheckReadmeReposTests(unittest.TestCase):
    def test_extract_linked_repos(self):
        md = (
            "[A](https://github.com/joe-shenouda/kestrelvault)\n"
            "[B](https://github.com/joe-shenouda/diffscope/releases)\n"
            "[Other](https://github.com/someone-else/other)\n"
        )
        self.assertEqual(crr.extract_linked_repos(md, "joe-shenouda"), {"kestrelvault", "diffscope"})

    def test_find_missing_skips_archived_private_and_profile_repo(self):
        md = "[A](https://github.com/joe-shenouda/kestrelvault)\n"
        repos = [
            {"name": "kestrelvault", "archived": False, "private": False},
            {"name": "joe-shenouda", "archived": False, "private": False},
            {"name": "old-archived", "archived": True, "private": False},
            {"name": "secret-repo", "archived": False, "private": True},
            {"name": "diffscope", "archived": False, "private": False},
        ]
        self.assertEqual(crr.find_missing_repos(md, repos, "joe-shenouda"), ["diffscope"])

    def test_profile_readme_covers_all_24_repos_and_ai_agent_tools(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        repos = crr.normalize_repo_list(ALL_PUBLIC_REPOS)
        self.assertEqual(crr.find_missing_repos(readme, repos, "joe-shenouda"), [])

        # Ensure zero trailing whitespace (matches CI profile check)
        trailing = [i + 1 for i, line in enumerate(readme.splitlines()) if line.rstrip() != line]
        self.assertEqual(trailing, [])

        # Ensure Open-source tools for AI agents includes diffscope, ferrohttp, cistep
        ai_section = readme.split("### Open-source tools for AI agents", 1)[1].split("---", 1)[0]
        for tool in ("agent-airlock", "agent-ctxtop", "pg-migration-skill", "diffscope", "ferrohttp", "cistep", "defenderskills", "evtxlens", "kestrelvault"):
            self.assertIn(f"https://github.com/joe-shenouda/{tool}", ai_section)

    def test_cli_offline_mode_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            ok_json = os.path.join(d, "ok.json")
            Path(ok_json).write_text(json.dumps(ALL_PUBLIC_REPOS), encoding="utf-8")
            self.assertEqual(crr.main(["--readme", str(ROOT / "README.md"), "--repos-json", ok_json]), 0)

            bad_json = os.path.join(d, "bad.json")
            Path(bad_json).write_text(json.dumps(ALL_PUBLIC_REPOS + ["brand-new-unlisted-repo"]), encoding="utf-8")
            self.assertEqual(crr.main(["--readme", str(ROOT / "README.md"), "--repos-json", bad_json]), 1)


if __name__ == "__main__":
    unittest.main()
