#!/usr/bin/env python3
"""Download every RSS/Atom feed declared in data/sources.json.

This is a no-LLM, no-paid-API ingestion step. It writes:
- data/rss_latest.json: deduplicated article inventory for the editorial task
- data/source_health.json: per-feed availability and parsing diagnostics
"""
import datetime as dt
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCES_FILE = DATA / "sources.json"
ITEMS_FILE = DATA / "rss_latest.json"
HEALTH_FILE = DATA / "source_health.json"
TZ = ZoneInfo("Europe/Madrid")
MAX_ITEMS_PER_FEED = 50
MAX_TOTAL_ITEMS = 1200
TIMEOUT = 22
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ElQuioscoRSS/2.0; +https://pabloplazamo-hub.github.io/el-quiosco/)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
}

def local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()

def child_text(node, names):
    wanted = {n.lower() for n in names}
    for child in list(node):
        if local_name(child.tag) in wanted:
            value = "".join(child.itertext()).strip()
            if value:
                return value
    return ""

def clean(value, limit=900):
    value = html.unescape(re.sub(r"<[^>]*>", " ", value or ""))
    value = re.sub(r"\s+", " ", value).strip()
    return value[:limit]

def valid_http_url(value):
    try:
        parsed = urllib.parse.urlparse(value)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False

def parse_feed(payload):
    root = ET.fromstring(payload)
    nodes = [node for node in root.iter() if local_name(node.tag) in ("item", "entry")]
    parsed = []
    for node in nodes[:MAX_ITEMS_PER_FEED]:
        title = clean(child_text(node, ("title",)), 350)
        link = ""
        for child in list(node):
            if local_name(child.tag) == "link":
                href = child.attrib.get("href", "").strip()
                rel = child.attrib.get("rel", "alternate")
                if href and rel in ("alternate", ""):
                    link = href
                    break
                if href and not link:
                    link = href
                if child.text and child.text.strip() and not link:
                    link = child.text.strip()
        if not link:
            link = child_text(node, ("link", "guid", "id"))
        if not title or not valid_http_url(link):
            continue
        published = child_text(node, ("pubdate", "published", "updated", "date", "issued"))
        summary = clean(child_text(node, ("description", "summary", "content", "encoded")), 700)
        guid = child_text(node, ("guid", "id"))
        parsed.append({
            "title": title,
            "url": link,
            "published_at": published,
            "summary": summary,
            "guid": guid,
        })
    return parsed

def read_feed(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        status = getattr(response, "status", 200)
        payload = response.read(4_000_000)
    if not payload.strip():
        raise ValueError("El servidor devolvió una respuesta vacía")
    return status, parse_feed(payload)

def topics_for_feed(source, group, label):
    label_lower = (label or "").lower()
    group_lower = (group or "").lower()
    if "internacional" in label_lower:
        return ["Internacional", "Geopolítica"]
    if "econom" in label_lower:
        return ["Economía", "Empresas"]
    if "cultur" in label_lower or "babelia" in label_lower:
        return ["Cultura", "Libros", "Crítica literaria"]
    if "ciencia" in label_lower:
        return ["Ciencia", "Tecnología"]
    if "valencia" in label_lower or "comunitat" in label_lower:
        return ["Comunitat Valenciana", "València"]
    if "política" in label_lower or "politica" in label_lower:
        return ["Política"] + (["Comunitat Valenciana", "València"] if "valenciana" in group_lower else ["España"])
    if "españa" in label_lower:
        return ["España", "Política"]
    return list(source.get("topics", []))

def publication_sort_key(item):
    value = (item.get("published_at") or "").strip()
    if not value:
        return float("-inf")
    try:
        from email.utils import parsedate_to_datetime
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=TZ)
            return parsed.timestamp()
        except (TypeError, ValueError, OverflowError):
            return float("-inf")

def main():
    now = dt.datetime.now(TZ)
    stamp = now.isoformat(timespec="seconds")
    config = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    feed_statuses = []
    items_by_url = {}
    declared_rss = 0

    for group in config.get("groups", []):
        for source in group.get("sources", []):
            if source.get("kind") != "rss":
                continue
            urls = source.get("urls") or []
            for feed in urls:
                url = feed.get("url", "")
                label = feed.get("label") or source.get("name") or source.get("id")
                declared_rss += 1
                feed_topics = topics_for_feed(source, group.get("label", ""), label)
                status_row = {
                    "source_id": source.get("id", ""),
                    "source": source.get("name", ""),
                    "group": group.get("label", ""),
                    "feed": label,
                    "url": url,
                    "checked_at": stamp,
                    "status": "error",
                    "http_status": None,
                    "item_count": 0,
                    "error": None,
                }
                try:
                    http_status, entries = read_feed(url)
                    status_row["http_status"] = http_status
                    status_row["item_count"] = len(entries)
                    status_row["status"] = "ok" if entries else "empty"
                    for entry in entries:
                        key = entry["url"].rstrip("/").lower()
                        if key not in items_by_url:
                            items_by_url[key] = {
                                **entry,
                                "source_id": source.get("id", ""),
                                "source": source.get("name", ""),
                                "group": group.get("label", ""),
                                "topics": feed_topics,
                                "feeds": [],
                                "first_seen_at": stamp,
                            }
                        item = items_by_url[key]
                        for topic in feed_topics:
                            if topic not in item["topics"]:
                                item["topics"].append(topic)
                        origin = {"source_id": source.get("id", ""), "source": source.get("name", ""), "feed": label, "feed_url": url}
                        if origin not in item["feeds"]:
                            item["feeds"].append(origin)
                except urllib.error.HTTPError as exc:
                    status_row["http_status"] = exc.code
                    status_row["error"] = f"HTTP {exc.code}: {str(exc.reason)[:180]}"
                except Exception as exc:
                    status_row["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
                feed_statuses.append(status_row)
                time.sleep(0.15)

    items = sorted(
        items_by_url.values(),
        key=publication_sort_key,
        reverse=True,
    )[:MAX_TOTAL_ITEMS]
    non_rss_sources = []
    for group in config.get("groups", []):
        for source in group.get("sources", []):
            if source.get("kind") != "rss":
                non_rss_sources.append({
                    "source_id": source.get("id", ""),
                    "source": source.get("name", ""),
                    "group": group.get("label", ""),
                    "kind": source.get("kind", ""),
                    "url": source.get("url") or source.get("homepage"),
                    "status": "not_rss",
                    "note": "Debe consultarse mediante página web o búsqueda; no se ha intentado leer como feed.",
                })

    health = {
        "checked_at": stamp,
        "timezone": "Europe/Madrid",
        "declared_rss_feeds": declared_rss,
        "ok_feeds": sum(1 for row in feed_statuses if row["status"] == "ok"),
        "empty_feeds": sum(1 for row in feed_statuses if row["status"] == "empty"),
        "failed_feeds": sum(1 for row in feed_statuses if row["status"] == "error"),
        "article_count": len(items),
        "feeds": feed_statuses,
        "non_rss_sources": non_rss_sources,
    }
    inventory = {
        "generated_at": stamp,
        "timezone": "Europe/Madrid",
        "purpose": "Inventario de descubrimiento RSS. Los titulares y extractos son pistas: verificar cada artículo original antes de publicarlo.",
        "feed_count": declared_rss,
        "item_count": len(items),
        "items": items,
    }
    DATA.mkdir(parents=True, exist_ok=True)
    ITEMS_FILE.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    HEALTH_FILE.write_text(json.dumps(health, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Feeds RSS comprobados: {declared_rss}; correctos: {health['ok_feeds']}; vacíos: {health['empty_feeds']}; fallidos: {health['failed_feeds']}")
    print(f"Artículos únicos recogidos: {len(items)}")
    for row in feed_statuses:
        print(f"{row['status'].upper():5} {row['source']} · {row['feed']}: {row['item_count']} · {row['url']}" + (f" · {row['error']}" if row["error"] else ""))
    if declared_rss == 0:
        raise SystemExit("No hay feeds RSS declarados en data/sources.json")

if __name__ == "__main__":
    main()
