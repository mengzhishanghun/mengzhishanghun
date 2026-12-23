"""把组织下公开的开源项目写入主页 README；只用标准库。"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ORGS = ["MZSH-Tools", "MZSH-ObsidianPlugins"]
# 按仓库主题标签分组，从上到下取第一个匹配；都不匹配归入“其他”。
GROUPS = [
    ("UE 工具", {"unreal-engine", "ue5"}),
    ("Perforce 工具", {"perforce", "p4"}),
    ("写作与博客", {"markdown", "blog", "obsidian-plugin"}),
]
OTHER = "其他"
README = Path(__file__).resolve().parents[2] / "README.md"
BLOCK = re.compile(r"(<!-- REPO_LIST:START -->\n).*?(<!-- REPO_LIST:END -->)", re.DOTALL)


def fetch(org):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "repo-list-updater"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/orgs/{org}/repos?type=public&per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
            batch = json.load(response)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def visible(repo):
    return not (repo["private"] or repo["fork"] or repo["archived"] or repo["name"].startswith("."))


def render(repos):
    grouped = {title: [] for title, _ in GROUPS} | {OTHER: []}
    for repo in sorted(repos, key=lambda item: item["name"].lower()):
        topics = set(repo.get("topics") or [])
        title = next((name for name, tags in GROUPS if tags & topics), OTHER)
        text = " ".join((repo["description"] or "").split())
        grouped[title].append(f"- [{repo['name']}]({repo['html_url']})" + (f"：{text}" if text else ""))
    return "\n\n".join(f"**{title}**\n\n" + "\n".join(lines) for title, lines in grouped.items() if lines) + "\n"


def main():
    repos = [repo for org in ORGS for repo in fetch(org) if visible(repo)]
    if not repos:
        sys.exit("没有取到公开项目，保留现有列表")
    old = README.read_text(encoding="utf-8")
    new, count = BLOCK.subn(lambda match: match[1] + render(repos) + match[2], old)
    if count != 1:
        sys.exit("README 缺少唯一的 REPO_LIST 标记")
    if new != old:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(f"{len(repos)} 个项目，" + ("已更新" if new != old else "无变化"))


if __name__ == "__main__":
    main()
