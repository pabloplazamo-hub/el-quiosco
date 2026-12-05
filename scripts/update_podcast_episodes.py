#!/usr/bin/env python3
"""Actualiza los últimos episodios de los podcasts del catálogo mediante RSS/Atom."""
import datetime as dt
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "podcasts.json"
OUTPUT = ROOT / "data" / "podcast-episodes.json"
ATOM = "{http://www.w3.org/2005/Atom}"
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
CONTENT = "{http://purl.org/rss/1.0/modules/content/}"

def clean(value, limit=1200):
    value = html.unescape(re.sub(r"<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", value).strip()[:limit]

def child_text(node, *names):
    for name in names:
        child = node.find(name)
        if child is not None and child.text:
            return child.text.strip()
    return ""

def entry_link(node):
    link = child_text(node, "link")
    if link:
        return link
    for item in node.findall(ATOM + "link"):
        if item.attrib.get("rel", "alternate") == "alternate":
            return item.attrib.get("href", "")
    return ""

def published(node):
    raw = child_text(node, "pubDate", "published", "updated", ATOM + "published", ATOM + "updated")
    if not raw:
        return ""
    try:
        value = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            value = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return raw[:40]
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return value.astimezone(dt.timezone.utc).isoformat()

def feed_artwork(root):
    """Devuelve la portada declarada por el editor en el canal RSS/Atom."""
    candidates = [
        root.find("./channel/" + ITUNES + "image"),
        root.find("./" + ATOM + "icon"),
        root.find("./" + ATOM + "logo"),
    ]
    for node in candidates:
        if node is not None:
            url = node.attrib.get("href", "") or (node.text or "").strip()
            if url.startswith("https://") or url.startswith("http://"):
                return url
    image = root.find("./channel/image/url")
    if image is not None and image.text:
        url = image.text.strip()
        if url.startswith("https://") or url.startswith("http://"):
            return url
    return ""


def fetch_feed(podcast):
    request = urllib.request.Request(
        podcast["rss_url"],
        headers={"User-Agent": "ElQuioscoPodcastDirectory/1.0 (+https://pabloplazamo-hub.github.io/el-quiosco/)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read(4_000_000)
    root = ET.fromstring(payload)
    artwork = feed_artwork(root)
    if artwork:
        podcast["image_url"] = artwork
    nodes = root.findall(".//item") or root.findall(".//" + ATOM + "entry")
    found = []
    for node in nodes[:30]:
        title = clean(child_text(node, "title", ATOM + "title"), 240)
        if not title:
            continue
        description = clean(child_text(node, "description", CONTENT + "encoded", "summary", ATOM + "summary"), 700)
        guid = child_text(node, "guid", "id", ATOM + "id") or entry_link(node) or title
        found.append({
            "id": re.sub(r"[^a-zA-Z0-9_-]+", "-", podcast["id"] + "-" + guid).strip("-")[:180],
            "podcast_id": podcast["id"],
            "title": title,
            "description": description,
            "published_at": published(node),
            "episode_url": entry_link(node),
            "spotify_url": podcast.get("spotify_url", ""),
        })
    return found

def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    episodes = []
    failures = []
    catalog_changed = False
    podcasts = [p for p in catalog.get("podcasts", []) if p.get("rss_url")]
    if not podcasts:
        print("El catálogo todavía no contiene fuentes RSS; no hay nada que actualizar.")
        return
    for podcast in podcasts:
        feed = podcast.get("rss_url")
        if not feed:
            continue
        try:
            previous_image = podcast.get("image_url", "")
            episodes.extend(fetch_feed(podcast))
            if podcast.get("image_url", "") != previous_image:
                catalog_changed = True
            print(f"OK {podcast.get('title', podcast['id'])}")
        except Exception as exc:
            failures.append((podcast.get("title", podcast["id"]), str(exc)))
            print(f"ERROR {podcast.get('title', podcast['id'])}: {exc}")
    if catalog_changed:
        CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    episodes.sort(key=lambda item: item.get("published_at", ""), reverse=True)
    payload = {
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "episodes": episodes[:500],
        "feed_errors": [{"podcast": name, "error": error[:240]} for name, error in failures],
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Guardados {min(len(episodes), 500)} episodios; fuentes con error: {len(failures)}")

if __name__ == "__main__":
    main()
