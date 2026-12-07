#!/usr/bin/env python3
"""Download and locally pin literary cover images, validating ISBN metadata where available."""
import json, os, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/literary_releases.json"
COVERS = ROOT / "assets/covers"
COVERS.mkdir(parents=True, exist_ok=True)

def request(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ElQuiosco/1.0 (literary cover catalog)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
    if not (ctype.startswith("image/") or data[:3] == b"\xff\xd8\xff" or data.startswith(b"\x89PNG") or data[:6] in (b"GIF87a", b"GIF89a") or data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        raise ValueError("La respuesta no es una imagen")
    return data

def google_cover(book):
    isbn = re.sub(r"[^0-9Xx]", "", book.get("isbn", ""))
    if not isbn:
        return None
    url = "https://www.googleapis.com/books/v1/volumes?" + urllib.parse.urlencode({"q": "isbn:" + isbn, "maxResults": 5, "printType": "books"})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"ElQuiosco/1.0"}), timeout=20) as r:
            payload = json.load(r)
        for item in payload.get("items", []):
            info = item.get("volumeInfo", {})
            ids = {re.sub(r"[^0-9Xx]", "", x.get("identifier", "")) for x in info.get("industryIdentifiers", [])}
            if isbn not in ids:
                continue
            title = (info.get("title") or "").casefold()
            wanted = (book.get("title") or "").casefold()
            if wanted and wanted not in title and title not in wanted:
                continue
            images = info.get("imageLinks", {})
            candidate = images.get("extraLarge") or images.get("large") or images.get("medium") or images.get("thumbnail")
            if candidate:
                return candidate.replace("http://", "https://")
    except Exception as e:
        print(f"Google Books {book.get('title')}: {e}")
    return None

def imosver_candidate(book):
    isbn = re.sub(r"[^0-9]", "", book.get("isbn", ""))
    if len(isbn) != 13:
        return None
    # Distributor image convention; downloaded only after the server returns actual image bytes.
    return f"https://static.imosver.com/imagenes_small/{isbn[:7]}/{isbn[:12]}.jpg"

def main():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    downloaded = []
    failed = []
    for book in data.get("books", []):
        slug = re.sub(r"[^a-z0-9]+", "-", book.get("id", "book").lower()).strip("-")
        target = COVERS / f"{slug}.jpg"
        candidates = [google_cover(book), imosver_candidate(book), book.get("cover_url")]
        saved = False
        for url in dict.fromkeys(x for x in candidates if x):
            try:
                blob = request(url)
                target.write_bytes(blob)
                book["cover_url"] = f"../assets/covers/{target.name}"
                book["cover_source"] = url
                book["cover_alt"] = f"Cubierta de {book.get('title','')}, edición española"
                downloaded.append(book.get("title"))
                saved = True
                break
            except Exception as e:
                print(f"No válida {book.get('title')} desde {url}: {e}")
        if not saved:
            failed.append(book.get("title"))
        time.sleep(0.25)
    data["covers_checked_at"] = time.strftime("%Y-%m-%d")
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Descargadas: {len(downloaded)}; pendientes: {len(failed)}")
    print("Pendientes:", ", ".join(failed) if failed else "ninguna")

if __name__ == "__main__":
    main()
