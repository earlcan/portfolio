"""Fetch the Medium RSS feed, write posts.json and pre-render the latest posts into index.html.

The pre-rendered list lets crawlers that do not run JavaScript (Bing, AI search bots) see the posts.
Runs daily from .github/workflows/medium.yml. Standard library only.
"""
import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED_URL = "https://medium.com/feed/@ercanvari"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "posts.json"
INDEX = ROOT / "index.html"
START, END = "<!-- posts:start -->", "<!-- posts:end -->"
LATEST = 5
NS = {"content": "http://purl.org/rss/1.0/modules/content/"}


def text_excerpt(body, limit=180):
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def render_entry(p):
    d = datetime.date.fromisoformat(p["date"])
    e = lambda v: html.escape(v, quote=True)
    img = f'<img class="entry-img" src="{e(p["image"])}" alt="" loading="lazy">' if p["image"] else ""
    cls = "entry has-img" if p["image"] else "entry"
    return (
        f'<li class="{cls}"><a href="{e(p["url"])}" target="_blank" rel="noopener">'
        f'<span class="entry-date">{d:%b} {d.day}, {d.year}</span>'
        f'<span><span class="entry-title">{e(p["title"])}</span>'
        f'<span class="entry-excerpt">{e(p["excerpt"])}</span></span>{img}</a></li>'
    )


def prerender(posts):
    page = INDEX.read_text(encoding="utf-8")
    if START not in page or END not in page:
        return
    head, rest = page.split(START, 1)
    _, tail = rest.split(END, 1)
    items = "\n".join("            " + render_entry(p) for p in posts[:LATEST])
    INDEX.write_text(f"{head}{START}\n{items}\n            {END}{tail}", encoding="utf-8")


def main():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "sahinercan.com feed sync"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        root = ET.fromstring(resp.read())

    posts = []
    for item in root.iter("item"):
        body = item.findtext("content:encoded", default="", namespaces=NS)
        image = re.search(r'<img[^>]+src="([^"]+)"', body)
        posts.append({
            "title": item.findtext("title", "").strip(),
            "url": item.findtext("link", "").split("?")[0],
            "date": parsedate_to_datetime(item.findtext("pubDate")).date().isoformat(),
            "tags": [c.text for c in item.findall("category") if c.text],
            "image": image.group(1) if image else "",
            "excerpt": text_excerpt(body),
        })

    OUT.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prerender(posts)
    print(f"Wrote {len(posts)} posts to {OUT.name} and {INDEX.name}")


if __name__ == "__main__":
    main()
