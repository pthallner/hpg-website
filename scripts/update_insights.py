#!/usr/bin/env python3
"""Keeps the Insights page in step with the High Peaks Insights Substack.

What it does
  1. With --fetch, reads the Substack feed and saves it to insights/substack-cache.json.
  2. Combines those posts with the on-site articles listed in insights/posts.json,
     keeping only the posts that file allows, and applies their tags.
  3. Rewrites the article list on insights/index.html, between the
     POSTS:START and POSTS:END markers. Nothing else on the page changes.

The GitHub Action in .github/workflows/update-insights.yml runs this once a day
with --fetch. It commits only when the page actually changed, so the site
redeploys only when there is a new or edited post.

Run without --fetch to rebuild the list from the saved cache, for example after
editing tags in insights/posts.json. Uses the Python standard library only.
"""
import html
import json
import math
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "insights" / "posts.json"
CACHE = ROOT / "insights" / "substack-cache.json"
PAGE = ROOT / "insights" / "index.html"
START, END = "<!-- POSTS:START -->", "<!-- POSTS:END -->"
CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"


def fetch_feed(url):
    req = urllib.request.Request(url, headers={"User-Agent": "highpeaksgroup.com insights updater"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    posts = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        enclosure = item.find("enclosure")
        body = re.sub(r"<[^>]+>", " ", item.findtext(CONTENT_NS) or "")
        posts.append({
            "slug": link.rstrip("/").split("/")[-1],
            "title": html.unescape(item.findtext("title") or "").strip(),
            "url": link,
            "date": parsedate_to_datetime(item.findtext("pubDate")).date().isoformat(),
            "summary": html.unescape(item.findtext("description") or "").strip(),
            "image": enclosure.get("url") if enclosure is not None else "",
            "words": len(html.unescape(body).split()),
        })
    if not posts:
        raise SystemExit("The feed returned no posts; leaving the page unchanged.")
    return posts


def select_posts(config, cached):
    since = config.get("show_substack_posts_from") or "1900-01-01"
    rules = config.get("substack", {})
    chosen = []
    for p in cached:
        rule = rules.get(p["slug"], {})
        show = rule.get("show", p["date"] >= since)
        if not show:
            continue
        chosen.append({**p, "tags": rule.get("tags") or config.get("default_tags", []), "external": True})
    for a in config.get("site_articles", []):
        if a.get("show", True):
            chosen.append({**a, "external": False})
    # Dated posts newest first; undated on-site articles after them, in file order
    dated = sorted([p for p in chosen if p.get("date")], key=lambda p: p["date"], reverse=True)
    undated = [p for p in chosen if not p.get("date")]
    return dated + undated


def pretty_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def render(posts):
    cards = []
    for p in posts:
        e = html.escape
        tags = p.get("tags", [])
        meta = []
        if p.get("date"):
            meta.append(pretty_date(p["date"]))
        if p.get("words"):
            meta.append(f"{max(2, math.ceil(p['words'] / 230))} min read")
        if p["external"]:
            meta.append("On Substack")
        img = f'<img src="{e(p["image"])}" alt="" loading="lazy" width="760" height="386">' if p.get("image") else ""
        chips = "".join(f"<li>{e(t)}</li>" for t in tags)
        cards.append(
            f'  <li data-tags="{e("|".join(tags))}"><a class="card post-card" href="{e(p["url"])}">\n'
            f'    <span class="cover">{img}</span>\n'
            f'    <span class="post-body">\n'
            f'      <ul class="tags">{chips}</ul>\n'
            f'      <h3>{e(p["title"])}</h3>\n'
            f'      <p>{e(p.get("summary", ""))}</p>\n'
            f'      <span class="meta">{e("  |  ".join(meta))}</span>\n'
            f'    </span>\n'
            f'  </a></li>'
        )
    return '<ul class="post-grid" data-posts>\n' + "\n".join(cards) + "\n</ul>"


def main():
    config = json.loads(CONFIG.read_text())
    if "--fetch" in sys.argv:
        posts = fetch_feed(config["substack_feed"])
        CACHE.write_text(json.dumps({
            "_note": "Written by scripts/update_insights.py from the Substack feed. Do not edit by hand.",
            "posts": posts,
        }, indent=2, ensure_ascii=False) + "\n")
    cached = json.loads(CACHE.read_text())["posts"]
    page = PAGE.read_text()
    if START not in page or END not in page:
        raise SystemExit("insights/index.html is missing the POSTS markers.")
    before, rest = page.split(START, 1)
    _, after = rest.split(END, 1)
    new = before + START + "\n" + render(select_posts(config, cached)) + "\n" + END + after
    if new != page:
        PAGE.write_text(new)
        print("Insights page updated.")
    else:
        print("No change.")


if __name__ == "__main__":
    main()
