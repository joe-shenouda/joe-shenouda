#!/usr/bin/env python3
"""Verify that every public non-archived GitHub repository for an owner is linked in README.md.

Supports both live GitHub API queries and offline fixture checking via --repos-json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path


def extract_linked_repos(readme_text: str, owner: str) -> set[str]:
    """Return lowercase repository names linked to https://github.com/<owner>/<repo> in README."""
    pattern = re.compile(
        rf"https://github\.com/{re.escape(owner)}/([A-Za-z0-9_.-]+)(?:[/?#)\"'\s>]|$)",
        re.IGNORECASE,
    )
    found: set[str] = set()
    for match in pattern.finditer(readme_text):
        name = match.group(1).rstrip(".,;:")
        if name:
            found.add(name.lower())
    return found


def normalize_repo_list(raw) -> list[dict]:
    """Normalize a list of repo dicts or plain repo name strings into repo dicts."""
    if not isinstance(raw, list):
        raise ValueError("Expected a JSON list of repositories")
    out: list[dict] = []
    for item in raw:
        if isinstance(item, str):
            out.append({"name": item, "archived": False, "private": False})
        elif isinstance(item, dict) and item.get("name"):
            out.append(item)
    return out


def find_missing_repos(
    readme_text: str,
    repos: list[dict],
    owner: str,
    exclude: set[str] | None = None,
) -> list[str]:
    """Return sorted names of public non-archived repos missing from README.md."""
    excluded = {owner.lower()}
    if exclude:
        excluded |= {x.lower() for x in exclude}
    linked = extract_linked_repos(readme_text, owner)
    missing: list[str] = []
    for repo in repos:
        if repo.get("private") or repo.get("archived"):
            continue
        name = str(repo.get("name", "")).strip()
        if not name or name.lower() in excluded:
            continue
        if name.lower() not in linked:
            missing.append(name)
    return sorted(missing, key=str.lower)


def fetch_public_repos(owner: str, token: str | None = None) -> list[dict]:
    """Fetch all public repositories for owner via the GitHub REST API."""
    repos: list[dict] = []
    page = 1
    while True:
        url = f"https://api.github.com/users/{owner}/repos?type=public&per_page=100&page={page}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "joe-shenouda-profile-readme-check",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Check that all public GitHub repos appear in README.md.")
    ap.add_argument("--owner", default="joe-shenouda", help="GitHub username (default: joe-shenouda)")
    ap.add_argument("--readme", default="README.md", help="Path to profile README.md")
    ap.add_argument("--repos-json", default=None, help="Optional local JSON file with repo list (offline mode)")
    ap.add_argument(
        "--exclude",
        default="",
        help="Comma-separated repository names to ignore (the profile repo <owner> is always ignored)",
    )
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    readme_text = Path(args.readme).read_text(encoding="utf-8")
    if args.repos_json:
        raw = json.loads(Path(args.repos_json).read_text(encoding="utf-8"))
        repos = normalize_repo_list(raw)
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        repos = fetch_public_repos(args.owner, token=token)

    exclude = {x.strip() for x in args.exclude.split(",") if x.strip()}
    missing = find_missing_repos(readme_text, repos, args.owner, exclude=exclude)
    checked = [
        r for r in repos
        if not r.get("private") and not r.get("archived")
        and str(r.get("name", "")).lower() not in ({args.owner.lower()} | {x.lower() for x in exclude})
    ]
    if missing:
        print("Missing public repositories from README.md:", ", ".join(missing), file=sys.stderr)
        return 1
    print(f"README repo coverage OK: all {len(checked)} public repositories are linked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
