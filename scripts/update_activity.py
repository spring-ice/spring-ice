#!/usr/bin/env python3
"""Update the recent-activity section of README.md from the GitHub API."""

import json
import os
import re
import urllib.request
from pathlib import Path

USER = "spring-ice"
EVENTS_URL = "https://api.github.com/users/spring-ice/events/public?per_page=30"
REPOS_URL = "https://api.github.com/users/spring-ice/repos?per_page=100&sort=updated"
MAX_ITEMS = 5
EXCLUDED = {"spring-ice", "spring-ice.github.io"}
START = "<!-- ACTIVITY:START -->"
END = "<!-- ACTIVITY:END -->"


def fetch_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "spring-ice-activity-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def format_event(event, repo_urls):
    date = str(event.get("created_at", ""))[:10]
    repo = event.get("repo") or {}
    full_name = repo.get("name", "")
    if not date or not full_name:
        return None
    short_name = full_name.rsplit("/", 1)[-1]
    if short_name in EXCLUDED:
        return None
    repo_url = repo_urls.get(full_name) or f"https://github.com/{full_name}"
    repo_link = f"[{short_name}]({repo_url})"
    payload = event.get("payload") or {}
    event_type = event.get("type")
    if event_type == "PushEvent":
        return f"- {date} · 推送到 {repo_link}"
    if event_type == "CreateEvent":
        ref_type = payload.get("ref_type")
        ref = payload.get("ref")
        if ref_type == "repository":
            return f"- {date} · 创建仓库 {repo_link}"
        if ref_type == "branch" and ref:
            return f"- {date} · 在 {repo_link} 创建分支 `{ref}`"
        if ref_type == "tag" and ref:
            return f"- {date} · 在 {repo_link} 创建标签 `{ref}`"
        return None
    if event_type == "ReleaseEvent":
        release = payload.get("release") or {}
        tag = release.get("tag_name") or release.get("name") or ""
        url = release.get("html_url") or repo_url
        label = f"{short_name} {tag}".strip()
        return f"- {date} · 发布 [{label}]({url})"
    return None


def main():
    events = fetch_json(EVENTS_URL)
    try:
        repos = fetch_json(REPOS_URL)
    except Exception:
        repos = []
    repo_urls = {}
    if isinstance(repos, list):
        for repo in repos:
            if isinstance(repo, dict) and repo.get("full_name") and repo.get("html_url"):
                repo_urls[repo["full_name"]] = repo["html_url"]
    lines = []
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict):
                continue
            line = format_event(event, repo_urls)
            if line and line not in lines:
                lines.append(line)
            if len(lines) >= MAX_ITEMS:
                break
    if not lines and isinstance(repos, list):
        recent = sorted((r for r in repos if isinstance(r, dict) and r.get("pushed_at") and r.get("name") not in EXCLUDED), key=lambda r: r["pushed_at"], reverse=True)
        for repo in recent[:MAX_ITEMS]:
            date = str(repo["pushed_at"])[:10]
            lines.append(f"- {date} · 推送到 [{repo['name']}]({repo['html_url']})")
    if not lines:
        lines = ["- 暂无最近动态"]
    root = Path(__file__).resolve().parent.parent
    readme = root / "README.md"
    if not readme.exists():
        readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    block = START + "\n" + "\n".join(lines) + "\n" + END
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(text):
        raise SystemExit("ACTIVITY markers not found in README.md")
    new_text = pattern.sub(lambda _match: block, text, count=1)
    if new_text != text:
        readme.write_text(new_text, encoding="utf-8")
        print(f"Updated {readme} with {len(lines)} activity items.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
