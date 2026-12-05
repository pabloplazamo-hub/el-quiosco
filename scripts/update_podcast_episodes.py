#!/usr/bin/env python3
"""Reconstruye el catálogo y los últimos episodios desde Spotify."""
import base64
import datetime as dt
import difflib
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "podcasts.json"
OUTPUT = ROOT / "data" / "podcast-episodes.json"
SPOTIFY_API = "https://api.spotify.com/v1"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
_token = None

def request(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def access_token():
    global _token
    if _token:
        return _token
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise RuntimeError("Faltan SPOTIFY_CLIENT_ID y SPOTIFY_CLIENT_SECRET en GitHub Actions")
    auth = base64.b64encode((client_id + ":" + client_secret).encode()).decode()
    body = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
    result = request(SPOTIFY_TOKEN, body, {
        "Authorization": "Basic " + auth,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    _token = result["access_token"]
    return _token

def api(url):
    return request(url, headers={"Authorization": "Bearer " + access_token()})

def normalize(value):
    value = html.unescape(value or "").lower()
    value = re.sub(r"\([^)]*\)", " ", value)
    value = re.sub(r"[^a-z0-9áéíóúüñ]+", " ", value)
    return " ".join(value.split())

def resolve_show(podcast):
    # Si el catálogo ya contiene un ID verificado manualmente, usarlo directamente.
    known_id = podcast.get("spotify_show_id")
    if known_id:
        podcast["spotify_status"] = "connected"
        podcast["spotify_url"] = "https://open.spotify.com/show/" + known_id
        print(f"Spotify show verificado: {podcast['title']} -> {known_id}")
        return known_id
    query = podcast.get("spotify_query") or podcast["title"]
    url = SPOTIFY_API + "/search?" + urllib.parse.urlencode({
        "q": query, "type": "show", "limit": 10, "market": "ES"
    })
    result = api(url)
    items = (result.get("shows") or {}).get("items") or []
    target = normalize(podcast["title"])
    best, score = None, 0.0
    for item in items:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        name = normalize(item.get("name", ""))
        current = difflib.SequenceMatcher(None, target, name).ratio()
        if target and (target in name or name in target):
            current = max(current, min(len(target), len(name)) / max(len(target), len(name)))
        if current > score:
            best, score = item, current
    if not best or score < 0.72:
        print(f"NO ENCONTRADO en Spotify: {podcast['title']} (mejor coincidencia {score:.2f})")
        podcast["spotify_status"] = "not_found"
        podcast.pop("spotify_url", None)
        podcast.pop("spotify_show_id", None)
        return None
    podcast["spotify_show_id"] = best["id"]
    podcast["spotify_url"] = (best.get("external_urls") or {}).get(
        "spotify", "https://open.spotify.com/show/" + best["id"]
    )
    podcast["publisher"] = best.get("publisher") or podcast.get("publisher", "")
    podcast["description"] = best.get("description") or podcast.get("description", "")
    images = best.get("images") or []
    if images and images[0].get("url"):
        podcast["image_url"] = images[0]["url"]
    podcast["spotify_status"] = "connected"
    print(f"Spotify show: {podcast['title']} -> {best.get('name')} ({score:.2f})")
    return best["id"]

def show_episodes(show_id, title):
    url = SPOTIFY_API + f"/shows/{show_id}/episodes?" + urllib.parse.urlencode({
        "limit": 50, "market": "ES"
    })
    result = api(url)
    items = result.get("items") or []
    print(f"Spotify episodios: {title}: {len(items)}")
    return items

def iso_date(value):
    if not value:
        return ""
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(dt.timezone.utc).isoformat()
    except (ValueError, TypeError):
        return value

def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    episodes = []
    failures = []
    for podcast in catalog.get("podcasts", []):
        try:
            show_id = resolve_show(podcast)
            if not show_id:
                continue
            items = show_episodes(show_id, podcast["title"])
            for item in items:
                if not isinstance(item, dict) or not item.get("id"):
                    continue
                urls = item.get("external_urls") or {}
                spotify_url = urls.get("spotify") or "https://open.spotify.com/episode/" + item["id"]
                images = item.get("images") or []
                episodes.append({
                    "id": podcast["id"] + "-" + item["id"],
                    "podcast_id": podcast["id"],
                    "title": item.get("name") or "Episodio sin título",
                    "description": re.sub(r"\s+", " ", html.unescape(item.get("description") or "")).strip()[:1000],
                    "published_at": iso_date(item.get("release_date")),
                    "spotify_url": spotify_url,
                    "episode_url": spotify_url,
                    "image_url": images[0].get("url", "") if images else podcast.get("image_url", ""),
                    "duration_ms": item.get("duration_ms"),
                    "explicit": item.get("explicit", False),
                })
            time.sleep(0.15)
        except Exception as exc:
            failures.append({"podcast": podcast["title"], "error": str(exc)[:240]})
            print(f"ERROR {podcast['title']}: {exc}")
    catalog["updated_at"] = dt.datetime.now(dt.timezone.utc).date().isoformat()
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    episodes.sort(key=lambda item: item.get("published_at", ""), reverse=True)
    OUTPUT.write_text(json.dumps({
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "episodes": episodes[:1200],
        "feed_errors": failures,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    connected = sum(1 for p in catalog.get("podcasts", []) if p.get("spotify_status") == "connected")
    print(f"Catálogo: {connected}/{len(catalog.get('podcasts', []))} programas conectados; {len(episodes)} episodios; {len(failures)} errores.")

if __name__ == "__main__":
    main()
