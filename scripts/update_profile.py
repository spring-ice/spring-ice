#!/usr/bin/env python3
"""Auto-update profile README stack + project data from live GitHub data.

Stack = top languages by bytes across public repos + fixed platforms.
Project rows get live stars / language / last-push date.
Only the marked sections are rewritten; everything else is untouched.
"""
import json, os, re, urllib.request
from pathlib import Path

USER = "spring-ice"
README = Path(__file__).resolve().parent.parent / "README.md"
PLATFORMS = ["Cloudflare", "Linux", "Docker", "Git"]
EXCLUDE = {"spring-ice", "spring-ice.github.io"}
BADGE = {
    "Rust": ("Rust", "000000", "rust"), "Python": ("Python", "3776AB", "python"),
    "JavaScript": ("JavaScript", "F7DF1E", "javascript"), "TypeScript": ("TypeScript", "3178C6", "typescript"),
    "HTML": ("HTML", "E34F26", "html5"), "CSS": ("CSS", "1572B6", "css3"),
    "Go": ("Go", "00ADD8", "go"), "Shell": ("Shell", "89E051", "gnubash"),
    "Cloudflare": ("Cloudflare", "F38020", "cloudflare"), "Linux": ("Linux", "FCC624", "linux"),
    "Docker": ("Docker", "2496ED", "docker"), "Git": ("Git", "F05032", "git"),
}

def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}",
        headers={"User-Agent": "springice-profile", "Accept": "application/vnd.github+json",
                 **({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"} if os.environ.get("GITHUB_TOKEN") else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    repos = [r for r in api(f"/users/{USER}/repos?per_page=100") if not r["fork"] and r["name"] not in EXCLUDE]
    langs = {}
    for r in repos:
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception as e:
            print("languages failed", r["name"], e)
    top = [k for k, _ in sorted(langs.items(), key=lambda x: -x[1])[:5]]
    stack = top + [p for p in PLATFORMS if p not in top]
    plain = " · ".join(stack)
    badges = "\n".join(
        f"![{n}](https://img.shields.io/badge/{BADGE[n][0]}-{BADGE[n][1]}?style=flat-square&logo={BADGE[n][2]}&logoColor=white)"
        for n in stack if n in BADGE)
    text = README.read_text(encoding="utf-8")
    text = re.sub(r"<!-- STACK:START -->.*?<!-- STACK:END -->",
                  f"<!-- STACK:START -->\n{plain}\n\n{badges}\n<!-- STACK:END -->", text, flags=re.S)
    by_name = {r["name"]: r for r in repos}
    def row(m):
        name, url, desc = m.group(1), m.group(2), m.group(3).strip()
        r = by_name.get(name)
        if not r:
            return m.group(0)
        data = f"⭐ {r['stargazers_count']} · {r['language'] or '-'} · {r['pushed_at'][:10]}"
        return f"| [{name}]({url}) | {desc} | {data} |"
    text = re.sub(r"\| \[([^\]]+)\]\((https?://[^)]+)\) \| ([^|]+) \|[^|]*\|", row, text)
    README.write_text(text, encoding="utf-8")
    print("stack:", plain)

if __name__ == "__main__":
    main()
