"""
Builds the neofetch-style profile card (dark_mode.svg + light_mode.svg).

Run by .github/workflows/profile-card.yml every day. It pulls live stats
from the GitHub GraphQL API and rewrites both SVGs from scratch, so the
layout always lines up no matter how long the numbers get.

Locally:  python today.py --offline   (renders with placeholder stats)
          ACCESS_TOKEN=ghp_... USER_NAME=RozainMalik python today.py
"""

import datetime
import os
import sys
from xml.sax.saxutils import escape

import requests
from dateutil import relativedelta

# ============================================================
# Card content — edit these to change what the card says
# ============================================================

HANDLE = "rozain@github"

INFO = [
    (["OS"], "macOS, Linux"),
    (["Uptime"], "{age}"),
    (["Host"], "Software Developer & AI Researcher"),
    (["Kernel"], "Python"),
    (["IDE"], "VSCode"),
    None,
    (["Languages", "Programming"], "Python, C, C++, JavaScript"),
    (["Languages", "Computer"], "HTML, CSS, SQL, YAML"),
    (["Languages", "Real"], "English"),
    None,
    (["Frameworks", "ML"], "PyTorch, TensorFlow, Hugging Face"),
    (["Frameworks", "Web"], "React, Django, TailwindCSS"),
    (["Hobbies", "Software"], "AI Research, Building Systems"),
]

CONTACT = [
    (["GitHub"], "RozainMalik"),
    (["LinkedIn"], "rozain-shakeel"),
    (["Email"], "rozainmalik04@gmail.com"),
]

# ============================================================
# Colours — one palette per GitHub theme
# ============================================================

THEMES = {
    "dark_mode.svg": {
        "bg": "#11111b",
        "border": "#313244",
        "text": "#cdd6f4",
        "ascii": "#a6e3a1",
        "key": "#cba6f7",
        "value": "#94e2d5",
        "cc": "#585b70",
        "add": "#a6e3a1",
        "del": "#f38ba8",
    },
    "light_mode.svg": {
        "bg": "#eff1f5",
        "border": "#ccd0da",
        "text": "#4c4f69",
        "ascii": "#40a02b",
        "key": "#8839ef",
        "value": "#179299",
        "cc": "#9ca0b0",
        "add": "#40a02b",
        "del": "#d20f39",
    },
}

ASCII_ART = r"""


                   M#MM#%%
                  |jkM##%%%M
                  |;|jkM#%%%M
                   ;;;|jkM##M
                   ;;;;||HM#M
                    |;;|jkM##
                   |jjjkMMM#%%M
                 |;jkj|jkM###%#Hk
                 ;|||||||kM##Hj|H
               ; ;|||||||jjkMM|;Hk
              kj jMMM  jkkkHkj||Hj
              kHkk#M  ###MHjjjjkH
              ;;;      ##jMkHHH
                     M## jkHH
                    #M##MMM
                 ;;|jjkH
               jkkHkjHHH
             kkHHHH||jkj
           |kkkkHk  ;jkk
           jkkjkj  ;;|k
           jkjjk|  ;|
                 ;;
"""

# ============================================================
# Layout
# ============================================================

WIDTH, HEIGHT = 985, 530
ART_X, TEXT_X = 15, 390
TOP, LINE_H = 30, 20
COLS = 56  # characters per line in the text column


def span(cls, text):
    return '<tspan class="{}">{}</tspan>'.format(cls, escape(str(text)))


def header(title):
    """'title -————————' filling the full column width."""
    return escape(title) + " -" + "—" * (COLS - len(title) - 2)


def kv(keys, value, width=COLS):
    """'. Key.Sub: ....... value' padded with dots to `width` chars."""
    key_text = ".".join(keys)
    value = str(value)
    dots = max(1, width - 2 - len(key_text) - 1 - len(value) - 2)
    parts = [span("cc", ". ")]
    parts.append(".".join(span("key", k) for k in keys))
    parts.append(":")
    parts.append(span("cc", " " + "." * dots + " "))
    parts.append(span("value", value))
    return "".join(parts)


def stat(key, value, width):
    """Like kv() but for a fixed-width chunk of a stats line (no leading '. ')."""
    value = "{:,}".format(value) if isinstance(value, int) else str(value)
    dots = max(1, width - len(key) - 1 - len(value) - 2)
    return span("key", key) + ":" + span("cc", " " + "." * dots + " ") + span("value", value)


def build_lines(s):
    lines = [header(HANDLE)]
    for row in INFO:
        if row is None:
            lines.append(span("cc", ". "))
        else:
            keys, value = row
            lines.append(kv(keys, value.format(age=s["age"])))
    lines.append("")
    lines.append(header("- Contact"))
    for keys, value in CONTACT:
        lines.append(kv(keys, value))
    lines.append("")
    lines.append(header("- GitHub Stats"))

    contrib = "{:,}".format(s["contrib"]) if isinstance(s["contrib"], int) else s["contrib"]
    lines.append(
        span("cc", ". ")
        + stat("Repos", s["repos"], 14)
        + " {" + span("key", "Contributed") + ": " + span("value", contrib) + "}"
        + " | " + stat("Stars", s["stars"], COLS - 2 - 14 - 16 - len(str(contrib)) - 3)
    )
    lines.append(
        span("cc", ". ")
        + stat("Commits", s["commits"], 30)
        + " | " + stat("Followers", s["followers"], COLS - 2 - 30 - 3)
    )
    loc_total = s["loc_add"] - s["loc_del"] if isinstance(s["loc_add"], int) else s["loc_add"]
    fmt = lambda n: "{:,}".format(n) if isinstance(n, int) else str(n)
    tail = " ( " + span("add", fmt(s["loc_add"]) + "++") + ", " + span("del", fmt(s["loc_del"]) + "--") + " )"
    tail_len = len(" ( {}++, {}-- )".format(fmt(s["loc_add"]), fmt(s["loc_del"])))
    lines.append(span("cc", ". ") + stat("Lines of Code", loc_total, COLS - 2 - tail_len) + tail)
    return lines


def render(theme, s):
    out = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        '<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,monospace" '
        'width="{w}px" height="{h}px" font-size="16px">'.format(w=WIDTH, h=HEIGHT),
        "<style>",
        "@font-face { src: local('Consolas'), local('Consolas Bold'); font-family: 'ConsolasFallback';"
        " font-display: swap; -webkit-size-adjust: 109%; size-adjust: 109%; }",
        ".key {{fill: {key};}} .value {{fill: {value};}} .cc {{fill: {cc};}}".format(**theme),
        ".add {{fill: {add};}} .del {{fill: {del};}}".format(**theme),
        "text, tspan {white-space: pre;}",
        "</style>",
        '<rect width="{w}px" height="{h}px" fill="{bg}" stroke="{border}" stroke-width="2" rx="15"/>'.format(
            w=WIDTH, h=HEIGHT, **theme
        ),
        '<text x="{x}" y="{y}" fill="{ascii}">'.format(x=ART_X, y=TOP, **theme),
    ]
    for i, row in enumerate(ASCII_ART[1:].rstrip("\n").split("\n")):
        out.append('<tspan x="{}" y="{}">{}</tspan>'.format(ART_X, TOP + i * LINE_H, escape(row)))
    out.append("</text>")
    out.append('<text x="{x}" y="{y}" fill="{text}">'.format(x=TEXT_X, y=TOP, **theme))
    for i, line in enumerate(build_lines(s)):
        out.append('<tspan x="{}" y="{}">{}</tspan>'.format(TEXT_X, TOP + i * LINE_H, line))
    out.append("</text>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ============================================================
# GitHub API
# ============================================================


def gql(query, variables):
    r = requests.post(
        "https://api.github.com/graphql",
        json={"query": query, "variables": variables},
        headers={"Authorization": "bearer " + os.environ["ACCESS_TOKEN"]},
        timeout=60,
    )
    r.raise_for_status()
    body = r.json()
    if "errors" in body:
        raise RuntimeError(body["errors"])
    return body["data"]


def account_age(created_at):
    created = datetime.datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    d = relativedelta.relativedelta(datetime.datetime.now(datetime.timezone.utc), created)
    plural = lambda n, w: "{} {}{}".format(n, w, "" if n == 1 else "s")
    return ", ".join([plural(d.years, "year"), plural(d.months, "month"), plural(d.days, "day")])


def list_repos(login, affiliations):
    repos, cursor = [], None
    while True:
        data = gql(
            """query($login: String!, $aff: [RepositoryAffiliation], $cursor: String) {
              user(login: $login) {
                repositories(first: 100, after: $cursor, ownerAffiliations: $aff) {
                  totalCount
                  nodes { nameWithOwner stargazerCount isFork owner { login } }
                  pageInfo { hasNextPage endCursor }
                }
              }
            }""",
            {"login": login, "aff": affiliations, "cursor": cursor},
        )["user"]["repositories"]
        repos += data["nodes"]
        if not data["pageInfo"]["hasNextPage"]:
            return data["totalCount"], repos
        cursor = data["pageInfo"]["endCursor"]


def repo_loc(name_with_owner, author_id):
    """Commits, additions, deletions by the user on a repo's default branch."""
    owner, name = name_with_owner.split("/")
    commits = adds = dels = 0
    cursor = None
    while True:
        repo = gql(
            """query($owner: String!, $name: String!, $id: ID!, $cursor: String) {
              repository(owner: $owner, name: $name) {
                defaultBranchRef { target { ... on Commit {
                  history(first: 100, after: $cursor, author: {id: $id}) {
                    totalCount
                    nodes { additions deletions }
                    pageInfo { hasNextPage endCursor }
                  }
                } } }
              }
            }""",
            {"owner": owner, "name": name, "id": author_id, "cursor": cursor},
        )["repository"]
        if not repo or not repo["defaultBranchRef"]:
            return 0, 0, 0
        h = repo["defaultBranchRef"]["target"]["history"]
        commits = h["totalCount"]
        for n in h["nodes"]:
            adds += n["additions"]
            dels += n["deletions"]
        if not h["pageInfo"]["hasNextPage"]:
            return commits, adds, dels
        cursor = h["pageInfo"]["endCursor"]


def fetch_stats(login):
    user = gql(
        """query($login: String!) {
          user(login: $login) { id createdAt followers { totalCount } }
        }""",
        {"login": login},
    )["user"]

    owned_count, owned = list_repos(login, ["OWNER"])
    contrib_count, all_repos = list_repos(login, ["OWNER", "COLLABORATOR", "ORGANIZATION_MEMBER"])

    commits = adds = dels = 0
    for repo in all_repos:
        if repo["isFork"]:
            continue
        c, a, d = repo_loc(repo["nameWithOwner"], user["id"])
        commits += c
        adds += a
        dels += d

    return {
        "age": account_age(user["createdAt"]),
        "repos": owned_count,
        "contrib": contrib_count,
        "stars": sum(r["stargazerCount"] for r in owned),
        "commits": commits,
        "followers": user["followers"]["totalCount"],
        "loc_add": adds,
        "loc_del": dels,
    }


PLACEHOLDER = {
    "age": "N/A", "repos": 0, "contrib": 0, "stars": 0,
    "commits": 0, "followers": 0, "loc_add": 0, "loc_del": 0,
}

if __name__ == "__main__":
    stats = PLACEHOLDER if "--offline" in sys.argv else fetch_stats(os.environ["USER_NAME"])
    print(stats)
    here = os.path.dirname(os.path.abspath(__file__))
    for filename, theme in THEMES.items():
        with open(os.path.join(here, filename), "w", encoding="utf-8") as f:
            f.write(render(theme, stats))
        print("wrote", filename)
