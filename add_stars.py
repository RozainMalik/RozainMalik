"""
Adds stars from repos you contributed to (but don't own) to the star
count on the 3D contribution graph. Run by profile-3d.yml right after
the graph is generated.

Edit EXTRA_REPOS to add or remove repos.
"""

import os
import re
import sys

import requests

EXTRA_REPOS = [
    "Tajamul21/MedSPOT",
]

SVG_FILES = [
    "profile-3d-contrib/profile-violet-night.svg",
]

# The star count is the <text> right after the star icon, whose path starts with this.
STAR_ICON = 'd="M8 .25a.75.75 0 01.673.418'
NUMBER = re.compile(r"(<text[^>]*>)(\d+)(<title>)(\d+)(</title>)")


def stars(repo):
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    r = requests.get("https://api.github.com/repos/" + repo, headers=headers, timeout=30)
    r.raise_for_status()
    return r.json()["stargazers_count"]


def main():
    extra = 0
    for repo in EXTRA_REPOS:
        n = stars(repo)
        print("{}: {} stars".format(repo, n))
        extra += n

    for path in SVG_FILES:
        if not os.path.exists(path):
            print("skip, not found:", path)
            continue
        svg = open(path, encoding="utf-8").read()
        icon = svg.find(STAR_ICON)
        if icon == -1:
            print("skip, no star count in:", path)
            continue
        m = NUMBER.search(svg, icon)
        if not m:
            print("skip, star number not found in:", path)
            continue
        total = int(m.group(2)) + extra
        new = "{}{}{}{}{}".format(m.group(1), total, m.group(3), total, m.group(5))
        svg = svg[: m.start()] + new + svg[m.end():]
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print("{}: {} -> {} stars".format(path, m.group(2), total))


if __name__ == "__main__":
    sys.exit(main())
