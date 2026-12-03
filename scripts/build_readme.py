"""Rebuild the dynamic parts of the profile README.

Runs daily in GitHub Actions (.github/workflows/build.yml). Standard library only.

- Projects: fetches public repos of the owner, renders a light and a dark SVG card
  for each one into assets/cards/, and rewrites the block between
  <!-- projects:start --> and <!-- projects:end --> in README.md.
- Writing: renders data/writing.json into the block between
  <!-- writing:start --> and <!-- writing:end -->.

Which projects to show is set in data/config.json:
  "featured": ["repo-a", "repo-b"]   explicit order; empty = pick by stars / recency
  "max": 4                           how many cards at most
  "exclude": ["some-repo"]           never show these

Local test without network:  python scripts/build_readme.py --fixture fixture.json
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("PROFILE_USER", "AxsPlayer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

THEMES = {
    "dark": dict(bg="#0b0d10", ink="#ecebe6", muted="#8b949e", faint="#262b33", accent="#f0b35a"),
    "light": dict(bg="#faf9f6", ink="#16181c", muted="#5f6670", faint="#e4e6e9", accent="#c2570c"),
}
SANS = "'PingFang SC','Hiragino Sans GB','Noto Sans SC','Noto Sans CJK SC','Microsoft YaHei',-apple-system,'Segoe UI',sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
CW, CH = 600, 256  # card size


# ---------- data ----------

def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": USER})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def fetch_repos():
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed") or []
    out = []
    for r in repos:
        if r.get("fork") or r.get("archived") or r.get("private"):
            continue
        rel = api(f"/repos/{USER}/{r['name']}/releases/latest")
        out.append(dict(
            name=r["name"], url=r["html_url"], description=r.get("description") or "",
            language=r.get("language") or "", stars=r.get("stargazers_count", 0),
            pushed_at=r.get("pushed_at") or "", release=(rel or {}).get("tag_name", ""),
        ))
    return out


def select(repos, cfg):
    exclude = {USER.lower(), *[x.lower() for x in cfg.get("exclude", [])]}
    repos = [r for r in repos if r["name"].lower() not in exclude]
    featured = [f.lower() for f in cfg.get("featured", [])]
    if featured:
        by_name = {r["name"].lower(): r for r in repos}
        chosen = [by_name[f] for f in featured if f in by_name]
    else:
        chosen = sorted(repos, key=lambda r: (r["stars"], r["pushed_at"]), reverse=True)
    return chosen[: cfg.get("max", 4)]


# ---------- card rendering ----------

def text_width(s, size):
    """Rough rendered width: CJK ~1em, latin ~0.56em."""
    return sum(size if ord(c) > 0x2E80 else size * 0.56 for c in s)


def wrap(s, size, width, max_lines):
    lines, cur = [], ""
    tokens = re.findall(r"[⺀-￿]|[^\s⺀-￿]+|\s+", s)
    for tok in tokens:
        cand = cur + tok
        if text_width(cand, size) <= width or not cur:
            cur = cand
        else:
            lines.append(cur.rstrip())
            cur = tok.lstrip()
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and text_width(last + "…", size) > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    return lines


def card_svg(r, t):
    pad = 40
    desc = wrap(r["description"] or "—", 20, CW - 2 * pad, 2)
    desc_svg = "".join(
        f'<text x="{pad}" y="{136 + i * 31}" font-family="{SANS}" font-size="20" fill="{t["muted"]}">{escape(l)}</text>'
        for i, l in enumerate(desc))
    name = r["name"]
    size = 34
    while text_width(name, size) > CW - 2 * pad and size > 18:
        size -= 1
    meta = [f"★ {r['stars']}"]
    if r["language"]:
        meta.append(r["language"])
    if r["release"]:
        meta.append(r["release"])
    meta_txt = "  ·  ".join(escape(m) for m in meta)
    updated = r["pushed_at"][:10]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" role="img" aria-label="{escape(name)}">
  <rect x="0.5" y="0.5" width="{CW - 1}" height="{CH - 1}" rx="16" fill="{t['bg']}" stroke="{t['faint']}"/>
  <text x="{pad}" y="52" font-family="{MONO}" font-size="14" letter-spacing="3.5" fill="{t['muted']}">PROJECT</text>
  <circle cx="{CW - pad - 4}" cy="48" r="4" fill="{t['accent']}"/>
  <text x="{pad - 1}" y="96" font-family="{SANS}" font-size="{size}" font-weight="600" letter-spacing="-0.3" fill="{t['ink']}">{escape(name)}</text>
  {desc_svg}
  <line x1="{pad}" y1="{CH - 60}" x2="{CW - pad}" y2="{CH - 60}" stroke="{t['faint']}"/>
  <text x="{pad}" y="{CH - 28}" font-family="{MONO}" font-size="16" xml:space="preserve" fill="{t['ink']}">{meta_txt}</text>
  <text x="{CW - pad}" y="{CH - 28}" text-anchor="end" font-family="{MONO}" font-size="16" fill="{t['muted']}">{updated}</text>
</svg>
'''


def render_projects(chosen):
    cards = ROOT / "assets" / "cards"
    cards.mkdir(parents=True, exist_ok=True)
    keep = set()
    for r in chosen:
        for mode, t in THEMES.items():
            f = cards / f"{r['name']}-{mode}.svg"
            f.write_text(card_svg(r, t), encoding="utf-8")
            keep.add(f.name)
    for f in cards.glob("*.svg"):
        if f.name not in keep:
            f.unlink()
    if not chosen:
        return "第一批项目正在整理，开源后会自动出现在这里。"

    def cell(r):
        return (f'<a href="{r["url"]}"><picture>'
                f'<source media="(prefers-color-scheme: dark)" srcset="./assets/cards/{r["name"]}-dark.svg">'
                f'<img alt="{escape(r["name"])}" src="./assets/cards/{r["name"]}-light.svg" width="49%">'
                f'</picture></a>')

    # Inline images two per row (GitHub draws borders on tables, so no table here).
    return "<p>\n" + "\n".join(cell(r) for r in chosen) + "\n</p>"


def render_writing():
    items = json.loads((ROOT / "data" / "writing.json").read_text(encoding="utf-8"))
    items = sorted(items, key=lambda x: x["date"], reverse=True)[:5]
    return "<br>\n".join(f'`{x["date"]}` &nbsp; [{x["title"]}]({x["url"]})' for x in items)


def replace_block(text, key, content):
    pat = re.compile(rf"(<!-- {key}:start -->).*?(<!-- {key}:end -->)", re.S)
    return pat.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text)


def main():
    cfg = json.loads((ROOT / "data" / "config.json").read_text(encoding="utf-8"))
    if "--fixture" in sys.argv:
        repos = json.loads(Path(sys.argv[sys.argv.index("--fixture") + 1]).read_text(encoding="utf-8"))
    else:
        repos = fetch_repos()
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = replace_block(text, "projects", render_projects(select(repos, cfg)))
    text = replace_block(text, "writing", render_writing())
    readme.write_text(text, encoding="utf-8")
    print(f"updated README at {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")


if __name__ == "__main__":
    main()
