#!/usr/bin/env python3
import urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    ("Levante-EMV · Comunitat Valenciana", "https://www.levante-emv.com/rss/section/4511"),
    ("Levante-EMV · Política", "https://www.levante-emv.com/rss/section/4509"),
    ("Las Provincias · Comunitat Valenciana", "https://www.lasprovincias.es/rss/2.0/?section=/comunitat"),
    ("Las Provincias · Política", "https://www.lasprovincias.es/rss/2.0/?section=/politica"),
    ("Las Provincias · Valencia ciudad", "https://www.lasprovincias.es/rss/2.0/?section=/valencia-ciudad"),
]

def text(node, tag):
    child = node.find(tag)
    return (child.text or "").strip() if child is not None else ""

for name, url in FEEDS:
    print("\\n" + name)
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ElQuioscoRSSCheck/1.0)", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"},
        )
        with urllib.request.urlopen(req, timeout=25) as response:
            status = response.status
            payload = response.read(2_000_000)
        root = ET.fromstring(payload)
        items = root.findall(".//item")
        if not items:
            items = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        print(f"HTTP {status} · {len(items)} entradas")
        for item in items[:8]:
            title = text(item, "title") or text(item, "{http://www.w3.org/2005/Atom}title")
            link = text(item, "link")
            if not link:
                atom_link = item.find("{http://www.w3.org/2005/Atom}link")
                link = atom_link.attrib.get("href", "") if atom_link is not None else ""
            if title:
                print(f"- {title} | {link}")
        if not items:
            print("AVISO: respuesta válida, pero no se encontraron entradas RSS/Atom.")
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}")
