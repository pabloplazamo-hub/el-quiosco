#!/usr/bin/env python3
"""Actualiza episodios desde RSS y enlaza su episodio exacto en Spotify cuando puede verificarlo."""
import base64
import datetime as dt
import difflib
import html
import json
import os
import re
import urllib.parse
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
SPOTIFY_API = "https://api.spotify.com/v1"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
_spotify_token = None
_spotify_shows = {}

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

def spotify_episode_link(node):
    """Solo acepta enlaces de episodio, nunca búsquedas ni páginas de programa."""
    raw = ET.tostring(node, encoding="unicode")
    match = re.search(r"https?://open\.spotify\.com/episode/([A-Za-z0-9]+)", raw)
    if not match:
        match = re.search(r"spotify:episode:([A-Za-z0-9]+)", raw)
    return "https://open.spotify.com/episode/" + match.group(1) if match else ""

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
    candidates = [
        root.find("./channel/" + ITUNES + "image"),
        root.find("./" + ATOM + "icon"),
        root.find("./" + ATOM + "logo"),
    ]
    for node in candidates:
        if node is not None:
            url = node.attrib.get("href", "") or (node.text or "").strip()
            if url.startswith(("https://", "http://")):
                return url
    image = root.find("./channel/image/url")
    if image is not None and image.text:
        url = image.text.strip()
        if url.startswith(("https://", "http://")):
            return url
    return ""

def spotify_request(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def spotify_access_token():
    global _spotify_token
    if _spotify_token:
        return _spotify_token
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        return ""
    auth = base64.b64encode((client_id + ":" + client_secret).encode()).decode()
    payload = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
    result = spotify_request(SPOTIFY_TOKEN, payload, {
        "Authorization": "Basic " + auth,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    _spotify_token = result.get("access_token", "")
    return _spotify_token

def normalize_title(value):
    value = html.unescape(value or "").lower()
    value = re.sub(r"\([^)]*\)", " ", value)
    value = re.sub(r"[^a-z0-9áéíóúüñ]+", " ", value)
    return " ".join(value.split())

def spotify_show_id(podcast):
    match = re.search(r"open\.spotify\.com/show/([A-Za-z0-9]+)", podcast.get("spotify_url", ""))
    return match.group(1) if match else ""

def spotify_show_episodes(podcast):
    show_id = spotify_show_id(podcast)
    token = spotify_access_token()
    if not show_id or not token:
        return []
    if show_id in _spotify_shows:
        return _spotify_shows[show_id]
    try:
        url = f"{SPOTIFY_API}/shows/{show_id}/episodes?limit=50&market=ES"
        result = spotify_request(url, headers={"Authorization": "Bearer " + token})
        items = result.get("items", [])
        _spotify_shows[show_id] = items
        print(f"Spotify: {len(items)} episodios consultados para {podcast.get('title', show_id)}")
        return items
    except Exception as exc:
        print(f"Spotify: no se pudo consultar {podcast.get('title', show_id)}: {exc}")
        _spotify_shows[show_id] = []
        return []

def match_spotify_episode(title, podcast, existing_url=""):
    """Devuelve el episodio Spotify solo si coincide por ID o por título con alta confianza."""
    items = spotify_show_episodes(podcast)
    if existing_url:
        match = re.search(r"open\.spotify\.com/episode/([A-Za-z0-9]+)", existing_url)
        if match:
            for item in items:
                if isinstance(item, dict) and item.get("id") == match.group(1):
                    return item
    target = normalize_title(title)
    if not target:
        return None
    best_item, best_score = None, 0.0
    for item in items:
        if not isinstance(item, dict):
            continue
        candidate = normalize_title(item.get("name", ""))
        if not candidate:
            continue
        score = difflib.SequenceMatcher(None, target, candidate).ratio()
        if target in candidate or candidate in target:
            score = max(score, min(len(target), len(candidate)) / max(len(target), len(candidate)))
        if score > best_score:
            best_item, best_score = item, score
    return best_item if best_score >= 0.88 else None

def fetch_feed(podcast):
    request = urllib.request.Request(
        podcast["rss_url"],
        headers={"User-Agent": "ElQuioscoPodcastDirectory/1.0 (+https://pabloplazamo-hub.github.io/el-quiosco/)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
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
            "spotify_url": spotify_episode_link(node),
        })
    return found

def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    episodes = []
    try:
        previous_payload = json.loads(OUTPUT.read_text(encoding="utf-8"))
        previous_episodes = {
            item.get("id"): item for item in previous_payload.get("episodes", [])
            if item.get("id")
        }
    except (OSError, ValueError, AttributeError):
        previous_episodes = {}
    failures = []
    catalog_changed = False
    podcasts = [p for p in catalog.get("podcasts", []) if p.get("rss_url")]
    if not podcasts:
        print("El catálogo todavía no contiene fuentes RSS; no hay nada que actualizar.")
        return
    spotify_enabled = bool(os.environ.get("SPOTIFY_CLIENT_ID") and os.environ.get("SPOTIFY_CLIENT_SECRET"))
    if not spotify_enabled:
        print("Spotify API desactivada: configura SPOTIFY_CLIENT_ID y SPOTIFY_CLIENT_SECRET en GitHub Actions para resolver enlaces individuales.")
    for podcast in podcasts:
        try:
            previous_image = podcast.get("image_url", "")
            found = fetch_feed(podcast)
            for episode in found:
                previous = previous_episodes.get(episode["id"], {})
                if previous.get("spotify_url"):
                    episode["spotify_url"] = previous["spotify_url"]
                if previous.get("image_url"):
                    episode["image_url"] = previous["image_url"]
                if spotify_enabled:
                    spotify_item = match_spotify_episode(
                        episode["title"], podcast, episode.get("spotify_url", "")
                    )
                    if spotify_item:
                        external_urls = spotify_item.get("external_urls") or {}
                        spotify_url = external_urls.get("spotify", "")
                        if not episode.get("spotify_url") and re.match(
                            r"https://open\.spotify\.com/episode/[A-Za-z0-9]+$", spotify_url
                        ):
                            episode["spotify_url"] = spotify_url
                        images = spotify_item.get("images") or []
                        if images and images[0].get("url"):
                            episode["image_url"] = images[0]["url"]
            episodes.extend(found)
            if podcast.get("image_url", "") != previous_image:
                catalog_changed = True
            linked = sum(bool(item.get("spotify_url")) for item in found)
            print(f"OK {podcast.get('title', podcast['id'])}: {linked}/{len(found)} episodios con enlace Spotify individual")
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
