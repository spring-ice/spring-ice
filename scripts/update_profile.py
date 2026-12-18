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

def fetch_repo_intro(name):
    """Project intro from the repo itself: first paragraph of its README.
    Same logic as springice.cc sync, so both homepages match."""
    try:
        req = urllib.request.Request(
            f"https://raw.githubusercontent.com/{USER}/{name}/main/README.md",
            headers={"User-Agent": "springice-profile"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode("utf-8")
    except Exception as exc:
        print("repo intro failed", name, exc)
        return None
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith(("#", "|", "<", "[", "!", "-", ">")):
            continue
        if "简体中文" in ln and "English" in ln:
            continue
        desc = re.sub(r"\*\*([^*]+)\*\*", r"\1", ln)
        desc = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", desc)
        desc = desc.replace("`", "").replace("自研", "").replace("与后台", "与 console 后台")
        desc = re.split(r"[；;]", desc)[0].strip()
        if len(desc) > 64:
            desc = re.split(r"(?<=[。])", desc)[0].strip()
        if len(desc) > 64:
            cut = max(desc.rfind("：", 0, 64), desc.rfind("，", 0, 64),
                      desc.rfind("、", 0, 64), desc.rfind(". ", 0, 64))
            desc = desc[:cut].rstrip("，、. ") if cut > 20 else desc[:64].rstrip() + "…"
        return desc.rstrip("。")
    return None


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
    def _row(m):
        intro = fetch_repo_intro(m.group(2))
        return m.group(1) + (intro or m.group(3)) + " |" if intro else m.group(0)
    text = re.sub(r"(\| \[<code>([\w-]+)</code>\]\(https://github\.com/spring-ice/[\w-]+\) \| )([^|]+)\|",
                  _row, text)
    text = re.sub(r"<!-- STACK:START -->.*?<!-- STACK:END -->",
                  f"<!-- STACK:START -->\n{badges}\n<!-- STACK:END -->", text, flags=re.S)
    README.write_text(text, encoding="utf-8")
    print("stack:", plain)

if __name__ == "__main__":
    main()
