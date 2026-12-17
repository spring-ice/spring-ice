"""Update the projects table in README.md from the GitHub API."""

import json
import os
import re
import urllib.request
from pathlib import Path

API_URL = "https://api.github.com/users/spring-ice/repos?per_page=100&sort=updated"
EXCLUDED = {"spring-ice", "spring-ice.github.io"}
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"
README = Path(__file__).resolve().parent.parent / "README.md"


def fetch_repos():
    headers = {
        "User-Agent": "spring-ice-profile-updater",
        "Accept": "application/vnd.github+json",
    }
    # Use the workflow GITHUB_TOKEN when available to avoid the low
    # unauthenticated API rate limit on shared runners.
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API_URL, headers=headers)
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def clean(value):
    if not value:
        return "—"
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip() or "—"


def main():
    repos = [
        repo
        for repo in fetch_repos()
        if not repo.get("fork") and repo.get("name") not in EXCLUDED
    ]
    repos.sort(key=lambda repo: repo.get("updated_at") or "", reverse=True)

    rows = []
    for repo in repos:
        name = repo["name"]
        url = repo["html_url"]
        description = clean(repo.get("description"))
        language = clean(repo.get("language"))
        rows.append(f"| [{name}]({url}) | {description} | {language} |")
    table = "\n".join(
        ["| Project | Description | Language |", "| --- | --- | --- |", *rows]
    )

    content = README.read_text(encoding="utf-8")
    # Drop a table header placed immediately before the start marker so the
    # generated table (which includes its own header) is not duplicated.
    content = re.sub(
        r"\| Project \| Description \| Language \|\n\| --- \| --- \| --- \|\n(?="
        + re.escape(START)
        + r")",
        "",
        content,
    )
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(content):
        raise SystemExit(f"Markers {START} / {END} not found in README.md")
    content = pattern.sub(lambda _: f"{START}\n{table}\n{END}", content, count=1)
    README.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
