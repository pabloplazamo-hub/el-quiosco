#!/usr/bin/env python3
"""Enriquece las fichas editoriales sin alterar la selección ni el criterio editorial.

Fuentes: Google Books API (principal) y Open Library (fallback de cubiertas).
La coincidencia bibliográfica se valida por ISBN; no se sustituyen títulos,
autores, editoriales, justificaciones ni reseñas editoriales.
"""
import json
import os
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "literary_releases.json"
GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY = "https://openlibrary.org"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "ElQuioscoLiteraryCatalog/1.0 (editorial metadata enrichment)"})
API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY", "").strip()


def clean_isbn(value):
    return re.sub(r"[^0-9Xx]", "", str(value or "")).upper()


def google_volume(book):
    isbn = clean_isbn(book.get("isbn"))
    if not isbn or not API_KEY:
        return None
    params = {"q": "isbn:" + isbn, "maxResults": 5, "printType": "books"}
    if API_KEY:
        params["key"] = API_KEY
    try:
        response = SESSION.get(GOOGLE_BOOKS, params=params, timeout=25)
        if response.status_code == 429:
            print("[AVISO] Google Books limita temporalmente las consultas; se probará Open Library.")
            return None
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"[AVISO] Google Books no disponible: {exc}")
        return None
    for item in response.json().get("items", []):
        info = item.get("volumeInfo", {})
        ids = {clean_isbn(x.get("identifier")) for x in info.get("industryIdentifiers", [])}
        if isbn in ids:
            return item
    return None


def openlibrary_records(books):
    isbns = [clean_isbn(book.get("isbn")) for book in books]
    keys = ["ISBN:" + isbn for isbn in isbns if isbn]
    if not keys:
        return {}
    response = SESSION.get(f"{OPEN_LIBRARY}/api/books",
        params={"bibkeys": ",".join(keys), "format": "json", "jscmd": "data"}, timeout=20)
    response.raise_for_status()
    return response.json()


def usable_cover(url):
    if not url:
        return False
    try:
        response = SESSION.get(url, timeout=20, stream=True, allow_redirects=True)
        ok = response.status_code == 200 and "image" in response.headers.get("Content-Type", "").lower()
        response.close()
        return ok
    except requests.RequestException:
        return False


def enrich(book, ol_records):
    changed = False
    try:
        item = google_volume(book)
        if item:
            info = item.get("volumeInfo", {})
            metadata = {
                "source": "Google Books",
                "verified_isbn": clean_isbn(book.get("isbn")),
                "title": info.get("title"),
                "subtitle": info.get("subtitle"),
                "authors": info.get("authors", []),
                "publisher": info.get("publisher"),
                "published_date": info.get("publishedDate"),
                "description": info.get("description"),
                "page_count": info.get("pageCount"),
                "language": info.get("language"),
                "categories": info.get("categories", []),
                "preview_link": info.get("previewLink"),
                "info_link": info.get("infoLink"),
                "average_rating": info.get("averageRating"),
                "ratings_count": info.get("ratingsCount"),
                "enriched_at": date.today().isoformat(),
            }
            book["bibliographic_metadata"] = {k: v for k, v in metadata.items() if v not in (None, [], "")}
            image_links = info.get("imageLinks", {})
            cover = image_links.get("thumbnail") or image_links.get("smallThumbnail")
            if cover and not book.get("cover_url"):
                book["cover_url"] = cover.replace("http://", "https://", 1)
                book["cover_alt"] = f"Cubierta de {book.get('title', '')}, de {book.get('author', '')}"
                book["cover_source"] = "Google Books"
                changed = True
            changed = True
        if not item:
            record = ol_records.get("ISBN:" + clean_isbn(book.get("isbn")))
            if record:
                cover = (record.get("cover") or {}).get("large") or (record.get("cover") or {}).get("medium")
                if cover and not book.get("cover_url") and usable_cover(cover):
                    book["cover_url"] = cover
                    book["cover_alt"] = f"Cubierta de {book.get('title', '')}, de {book.get('author', '')}"
                    book["cover_source"] = "Open Library"
                    changed = True
                book["bibliographic_metadata"] = {
                    "source": "Open Library",
                    "verified_isbn": clean_isbn(book.get("isbn")),
                    "title": record.get("title"),
                    "authors": [a.get("name") for a in record.get("authors", []) if a.get("name")],
                    "publishers": [p.get("name") for p in record.get("publishers", []) if p.get("name")],
                    "publish_date": record.get("publish_date"),
                    "number_of_pages": record.get("number_of_pages"),
                    "url": record.get("url"),
                    "enriched_at": date.today().isoformat(),
                }
                changed = True
    except (requests.RequestException, ValueError, KeyError) as exc:
        book["metadata_status"] = "pending"
        book["metadata_error"] = str(exc)[:240]
        print(f"[AVISO] {book.get('title')}: {exc}")
        return False

    if book.get("bibliographic_metadata"):
        book["metadata_status"] = "verified"
        book.pop("metadata_error", None)
    else:
        book["metadata_status"] = "not_found"
    return changed


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    books = data.get("books", [])
    changed = False
    verified = 0
    missing = []
    try:
        ol_records = openlibrary_records(books)
        print(f"Open Library: {len(ol_records)} registros recibidos.")
    except requests.RequestException as exc:
        print(f"[AVISO] Open Library no disponible: {exc}")
        ol_records = {}
    for book in books:
        old_status = book.get("metadata_status")
        old_error = book.get("metadata_error")
        if enrich(book, ol_records) or old_status != book.get("metadata_status") or old_error != book.get("metadata_error"):
            changed = True
        if book.get("metadata_status") == "verified":
            verified += 1
        else:
            missing.append(book.get("title"))
        time.sleep(0.05)
    data["metadata_updated_at"] = date.today().isoformat()
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Fichas: {len(books)} | verificadas: {verified} | pendientes: {len(missing)}")
    if missing:
        print("Pendientes de revisión: " + "; ".join(missing))
    print("JSON actualizado." if changed else "No se han encontrado nuevos metadatos.")


if __name__ == "__main__":
    main()
