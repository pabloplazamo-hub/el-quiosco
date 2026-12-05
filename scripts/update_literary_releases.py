#!/usr/bin/env python3
"""Busca exclusivamente imágenes de cubiertas para los libros ya seleccionados."""
import json
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "literary_releases.json"
GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY = "https://openlibrary.org"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "ElQuiosco/1.0 (book cover lookup)"})


def image_is_available(url):
    if not url:
        return False
    try:
        response = SESSION.get(url, timeout=18, stream=True, allow_redirects=True)
        ok = response.status_code == 200 and "image/" in response.headers.get("Content-Type", "").lower()
        response.close()
        return ok
    except requests.RequestException:
        return False


def google_cover(book):
    # Búsqueda por título y autor: no exige ISBN ni API key.
    query = f'intitle:"{book["title"]}" inauthor:"{book["author"]}"'
    try:
        response = SESSION.get(GOOGLE_BOOKS, params={"q": query, "maxResults": 10, "printType": "books"}, timeout=20)
        if response.status_code == 429:
            print(f"[AVISO] Google Books ha limitado la consulta de {book['title']}.")
            return None
        response.raise_for_status()
        items = response.json().get("items", [])
        title_key = normalize(book["title"])
        author_key = normalize(book["author"].split(" y ")[0])
        for item in items:
            info = item.get("volumeInfo", {})
            candidate_title = normalize(info.get("title", ""))
            candidate_authors = normalize(" ".join(info.get("authors", [])))
            if title_key in candidate_title or candidate_title in title_key:
                if author_key in candidate_authors or not candidate_authors:
                    links = info.get("imageLinks", {})
                    cover = links.get("extraLarge") or links.get("large") or links.get("medium") or links.get("small") or links.get("thumbnail")
                    if cover:
                        return cover.replace("http://", "https://", 1)
    except (requests.RequestException, ValueError) as exc:
        print(f"[AVISO] Google Books · {book['title']}: {exc}")
    return None


def normalize(value):
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or "").lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def openlibrary_cover(book):
    try:
        response = SESSION.get(f"{OPEN_LIBRARY}/search.json",
            params={"title": book["title"], "author": book["author"], "limit": 10, "fields": "title,author_name,cover_i,isbn"},
            timeout=20)
        response.raise_for_status()
        docs = response.json().get("docs", [])
        title_key = normalize(book["title"])
        author_key = normalize(book["author"].split(" y ")[0])
        for doc in docs:
            candidate_title = normalize(doc.get("title", ""))
            candidate_authors = normalize(" ".join(doc.get("author_name", [])))
            if (title_key in candidate_title or candidate_title in title_key) and (author_key in candidate_authors or not candidate_authors):
                cover_id = doc.get("cover_i")
                if cover_id:
                    return f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
    except (requests.RequestException, ValueError) as exc:
        print(f"[AVISO] Open Library · {book['title']}: {exc}")
    return None


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    books = data.get("books", [])
    found = 0
    pending = []
    changed = False
    for book in books:
        # No reemplazamos portadas ya asignadas: pueden proceder de la propia editorial.
        if book.get("cover_url"):
            found += 1
            continue
        cover = google_cover(book)
        source = "Google Books"
        if not cover:
            cover = openlibrary_cover(book)
            source = "Open Library"
        if cover and image_is_available(cover):
            book["cover_url"] = cover
            book["cover_alt"] = f'Cubierta de {book.get("title", "")}, de {book.get("author", "")}'
            book["cover_source"] = source
            found += 1
            changed = True
            print(f"[OK] {book['title']} · {source}")
        else:
            pending.append(book.get("title"))
            print(f"[PENDIENTE] {book.get('title')}: no se ha localizado una imagen.")
        time.sleep(0.25)
    data["covers_updated_at"] = date.today().isoformat()
    # Solo se guardan las URL y el texto alternativo de las cubiertas; la selección editorial no cambia.
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Libros: {len(books)} | con cubierta: {found} | pendientes: {len(pending)}")
    if pending:
        print("Pendientes: " + "; ".join(pending))
    print("JSON actualizado." if changed else "No se han encontrado cubiertas nuevas.")


if __name__ == "__main__":
    main()
