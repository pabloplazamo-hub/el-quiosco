#!/usr/bin/env python3
"""Build a conservative, rules-only manual edition from the RSS inventory.

This workflow never calls an LLM or a paid API. It preserves existing editorial
work (analysis, DOGV, film and literary material) and only adds recent RSS items.
"""
import datetime as dt
import email.utils
import json
import re
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EDITION_FILE = DATA / "edition.json"
RSS_FILE = DATA / "rss_latest.json"
SOURCES_FILE = DATA / "sources.json"
ARCHIVE_DIR = DATA / "archive"
TZ = ZoneInfo("Europe/Madrid")
WINDOW_HOURS = 36
STOP = set("""a al algo algunas algunos ante bajo cada como con contra cual cuando de del desde donde dos el ella ellas ellos en entre era es esa esas ese eso esos esta estaba estas este esto estos fue ha hacia hasta hay la las le les lo los mas me mi muy no o para pero por porque que quien se sin sobre su sus te tiene toda todas todo todos tras un una unas uno unos y ya""".split())

def parse_date(value):
    if not value:
        return None
    raw = str(value).strip()
    try:
        d = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            d = email.utils.parsedate_to_datetime(raw)
        except Exception:
            return None
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=TZ)
    return d.astimezone(TZ)

def display_date(value):
    d = parse_date(value)
    if not d:
        return ""
    months = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
              "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    return f"{d.day} {months[d.month-1][:3]} {d.year} · {d:%H:%M}"

def normalize_url(value):
    return str(value or "").strip().rstrip("/").lower()

def tokens(value):
    value = unicodedata.normalize("NFD", str(value or "").lower())
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    words = re.findall(r"[a-z0-9]{3,}", value)
    return {w for w in words if w not in STOP}

def similar(a, b):
    ta, tb = tokens(a), tokens(b)
    if len(ta & tb) < 3:
        return False
    return len(ta & tb) / max(1, len(ta | tb)) >= 0.72

def section_for(item):
    group = str(item.get("group", "")).lower()
    topics = " ".join(item.get("topics") or []).lower()
    url = str(item.get("url", "")).lower()
    source_id = str(item.get("source_id", "")).lower()
    if "comunitat valenciana" in group or "valencia" in group or source_id in {"levante", "las-provincias"}:
        return "valencia"
    if any(x in url for x in ("/local/valencia", "/comunitat", "/comunidad-valenciana", "/valencia/")):
        return "valencia"
    if "comunitat valenciana" in topics or "valencia" in topics or "valència" in topics:
        return "valencia"
    if "internacional" in topics or "geopolitica" in topics or any(x in url for x in ("/internacional/", "/mundo/")):
        return "internacional"
    if "econom" in topics or "empresas" in topics or any(x in url for x in ("/economia/", "/empresas/", "/markets/")):
        return "economia"
    if any(x in topics for x in ("cultura", "libros", "critica literaria")) or any(x in url for x in ("/cultura/", "/babelia/", "/libros/")):
        return "cultura"
    return "espana"

def source_priority(source_id, source_map):
    return source_map.get(source_id, {}).get("priority", "complementaria")

def build_coverage(item):
    return {
        "source": item.get("source") or item.get("source_id") or "RSS",
        "title": item.get("title", ""),
        "published_at": display_date(item.get("published_at")),
        "url": item.get("url", ""),
    }

def main():
    now = dt.datetime.now(TZ)
    today = now.date().isoformat()
    rss = json.loads(RSS_FILE.read_text(encoding="utf-8"))
    edition = json.loads(EDITION_FILE.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))

    source_map = {}
    for group in sources:
        for source in group.get("sources", []):
            source_map[source.get("id", "")] = source

    cutoff = now - dt.timedelta(hours=WINDOW_HOURS)
    fresh = []
    for item in rss.get("items", []):
        published = parse_date(item.get("published_at"))
        if not published or published < cutoff or published > now + dt.timedelta(hours=2):
            continue
        if not item.get("title") or not item.get("url", "").startswith(("http://", "https://")):
            continue
        fresh.append((published, item))
    fresh.sort(key=lambda pair: pair[0], reverse=True)

    stories = list(edition.get("stories") or [])
    by_url = {normalize_url(s.get("url")): s for s in stories if s.get("url")}
    additions = 0
    coverage_updates = 0

    # First merge exact-URL duplicates into existing editorial dossiers.
    unmatched = []
    for published, item in fresh:
        key = normalize_url(item.get("url"))
        existing = by_url.get(key)
        if existing:
            coverage = existing.setdefault("coverage", [])
            known = {normalize_url(c.get("url")) for c in coverage}
            if key not in known:
                coverage.append(build_coverage(item))
                coverage_updates += 1
            continue
        unmatched.append((published, item))

    # Merge strongly similar RSS headlines into existing editorial dossiers
    # before creating new clusters, so different outlets do not duplicate a
    # story already selected by the daily editorial process.
    remaining = []
    for published, item in unmatched:
        section = section_for(item)
        existing = next((s for s in stories
                         if s.get("section") == section and similar(s.get("title"), item.get("title"))), None)
        if existing:
            coverage = existing.setdefault("coverage", [])
            key = normalize_url(item.get("url"))
            known = {normalize_url(entry.get("url")) for entry in coverage}
            if key and key not in known:
                coverage.append(build_coverage(item))
                coverage_updates += 1
            if len({entry.get("source") for entry in coverage if entry.get("source")}) > 1:
                existing["importance"] = "principal"
        else:
            remaining.append((published, item))
    unmatched = remaining

    # Group only strongly similar headlines within the same section. This is
    # intentionally conservative: uncertain matches remain separate stories.
    clusters = []
    for published, item in unmatched:
        section = section_for(item)
        match = next((c for c in clusters if c["section"] == section and similar(c["items"][0][1].get("title"), item.get("title"))), None)
        if match:
            match["items"].append((published, item))
        else:
            clusters.append({"section": section, "items": [(published, item)]})

    for cluster in clusters:
        pairs = sorted(cluster["items"], key=lambda pair: (
            {"maxima": 0, "principal": 1, "complementaria": 2}.get(source_priority(pair[1].get("source_id"), source_map), 3),
            -pair[0].timestamp()
        ))
        lead_date, lead = pairs[0]
        coverage = []
        seen = set()
        for _, item in sorted(pairs, key=lambda pair: pair[0], reverse=True):
            key = normalize_url(item.get("url"))
            if key and key not in seen:
                coverage.append(build_coverage(item))
                seen.add(key)
        source_names = list(dict.fromkeys(c["source"] for c in coverage))
        story = {
            "section": cluster["section"],
            "importance": "principal" if len(source_names) > 1 else "relevante",
            "featured": False,
            "title": lead.get("title", ""),
            "summary": lead.get("summary", ""),
            "source": lead.get("source") or lead.get("source_id") or "RSS",
            "published_at": display_date(lead.get("published_at")),
            "url": lead.get("url", ""),
            "type": {
                "espana": "Actualidad · España",
                "valencia": "Actualidad · Comunitat Valenciana",
                "internacional": "Actualidad · Internacional",
                "economia": "Economía · Empresas y mercados",
                "cultura": "Cultura · Libros y artes"
            }.get(cluster["section"], "Actualidad"),
            "coverage": coverage,
            "image": "",
            "image_alt": "",
            "image_credit": "",
            "image_note": "Sin fotografía verificada; titular y extracto proceden del RSS."
        }
        stories.append(story)
        by_url[normalize_url(story["url"])] = story
        additions += 1

    # Existing editorial dossiers always retain their own copy and priority.
    def story_time(story):
        d = parse_date(story.get("published_at"))
        return d.timestamp() if d else 0
    stories.sort(key=lambda s: ({"principal": 0, "relevante": 1, "seguimiento": 2}.get(s.get("importance"), 3), -story_time(s)))

    edition["date"] = today
    edition["updated_at"] = now.strftime("%H:%M")
    edition["edition_label"] = f"Actualización manual · RSS (reglas) · {now:%H:%M}"
    edition["stories"] = stories

    qc = edition.setdefault("quality_control", {})
    qc["manual_rss_update"] = {
        "generated_at": now.isoformat(timespec="seconds"),
        "window_hours": WINDOW_HOURS,
        "rss_inventory_items": rss.get("item_count", len(rss.get("items", []))),
        "recent_items_considered": len(fresh),
        "new_dossiers_added": additions,
        "coverage_links_added": coverage_updates,
        "method": "Clasificación y agrupación heurística de titulares RSS; sin modelo generativo ni API de pago.",
        "limitations": "No verifica el contenido íntegro de los artículos. No genera análisis editorial, DOGV ni resúmenes nuevos. Se conservan sin cambios los análisis, DOGV y contenidos culturales de la edición anterior."
    }

    archive_name = f"{today}-manual-{now:%H%M}.json"
    archive_path = ARCHIVE_DIR / archive_name
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    archive_entry = {
        "date": now.strftime("%-d %B %Y"),
        "date_iso": today,
        "title": f"Actualización manual RSS · {now:%H:%M} · {len(stories)} noticias",
        "url": f"./data/archive/{archive_name}"
    }
    archive = [archive_entry] + [
        a for a in (edition.get("archive") or [])
        if a.get("url") != archive_entry["url"]
    ]
    edition["archive"] = archive[:30]

    snapshot = json.loads(json.dumps(edition, ensure_ascii=False))
    archive_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    EDITION_FILE.write_text(json.dumps(edition, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Edición manual RSS: {len(stories)} noticias; {additions} dossiers nuevos; {coverage_updates} enlaces de cobertura añadidos.")
    print("Se conservan analysis, dogv_analysis, film_releases y el resto del contenido editorial existente.")

if __name__ == "__main__":
    main()
