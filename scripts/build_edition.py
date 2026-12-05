#!/usr/bin/env python3
import datetime as dt, html, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"; ARCHIVE=DATA/"archive"; EDITION=DATA/"edition.json"
KEY=os.environ.get("OPENAI_API_KEY"); MODEL=os.environ.get("OPENAI_MODEL","gpt-6.1-sol")
TZ=ZoneInfo("Europe/Madrid")
SECTIONS=[
("espana","España y política nacional","Gobierno, partidos, Congreso, Senado, tribunales, sociedad, educación y sanidad"),
("valencia","Comunitat Valenciana","Generalitat, Les Corts, diputaciones, municipios, dana y reconstrucción, justicia, economía, empresas, agricultura, educación, sanidad, infraestructuras, sociedad, sucesos, cultura y deporte"),
("internacional","Internacional y geopolítica","Gobiernos, elecciones, diplomacia, guerras, Unión Europea, Estados Unidos, China, Rusia, Oriente Próximo, América Latina, África, Asia y seguridad"),
("economia","Economía y sociedad","Macroeconomía, empleo, empresas, mercados, banca, vivienda, precios, energía, consumo, fiscalidad, pensiones, tecnología, ciencia, clima y tendencias sociales"),
("cultura","Cultura","Libros, literatura, artes, exposiciones, cine, series, música, patrimonio, pensamiento, arquitectura, escena, festivales y premios")]
SOURCES="Reuters, AP, AFP, EFE, Europa Press, RTVE, El País, El Mundo, ABC, La Vanguardia, El Confidencial, elDiario.es, Público, Cadena SER, COPE, Onda Cero, Cinco Días, Expansión, Financial Times, The Guardian, BBC, Le Monde, Politico, Deutsche Welle; y para la Comunitat Valenciana Valencia Plaza, Levante-EMV, Las Provincias, À Punt, Valencia Extra y medios locales."
def fetch_editorial_feeds():
 import xml.etree.ElementTree as ET
 catalog=json.loads((DATA/"sources.json").read_text(encoding="utf-8"))
 feeds=[]
 for group in catalog.get("groups",[]):
  for source in group.get("sources",[]):
   if source.get("id") in {"elpais","elmundo","lavanguardia","elconfidencial","levante","las-provincias"}:
    for entry in source.get("urls",[]):
     if valid_url(entry.get("url","")):
      feeds.append((source.get("name",source.get("id","RSS"))+" · "+entry.get("label","Feed"),entry["url"]))
 collected=[]; statuses=[]; seen_urls=set()
 for name,url in feeds:
  if url in seen_urls: continue
  seen_urls.add(url)
  try:
   req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; ElQuiosco/1.0)","Accept":"application/rss+xml, application/atom+xml, application/xml, text/xml, */*"})
   with urllib.request.urlopen(req,timeout=22) as r:
    payload=r.read(2_000_000); status=getattr(r,"status",200)
   root=ET.fromstring(payload); items=root.findall(".//item")
   if not items: items=root.findall(".//{http://www.w3.org/2005/Atom}entry")
   count=0
   for item in items[:25]:
    def get_text(names):
     for tag in names:
      el=item.find(tag)
      if el is not None and (el.text or "").strip(): return (el.text or "").strip()
     return ""
    title=get_text(["title","{http://www.w3.org/2005/Atom}title"])
    link=get_text(["link"])
    if not link:
     el=item.find("{http://www.w3.org/2005/Atom}link")
     if el is not None: link=el.attrib.get("href","")
    desc=get_text(["description","{http://www.w3.org/2005/Atom}summary","{http://www.w3.org/2005/Atom}content"])
    date=get_text(["pubDate","{http://www.w3.org/2005/Atom}published","{http://www.w3.org/2005/Atom}updated"])
    author=get_text(["author","{http://www.w3.org/2005/Atom}author","{http://purl.org/dc/elements/1.1/}creator"])
    if title and valid_url(link):
     collected.append({"feed":name,"title":html.unescape(re.sub("<[^>]+>"," ",title)).strip(),"url":link.strip(),"date":date,"author":html.unescape(author),"description":html.unescape(re.sub("<[^>]+>"," ",desc)).strip()[:420]}); count+=1
   statuses.append(f"{name}: HTTP {status}, {count} titulares")
  except Exception as e: statuses.append(f"{name}: ERROR {type(e).__name__}: {str(e)[:160]}")
 print("Lectura de RSS editoriales: "+" | ".join(statuses))
 return collected,statuses
def post(url,payload):
 req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+KEY,"Content-Type":"application/json"},method="POST")
 with urllib.request.urlopen(req,timeout=150) as r: return json.loads(r.read().decode())
def response_text(r):
 return "\n".join(p.get("text","") for x in r.get("output",[]) if x.get("type")=="message" for p in x.get("content",[]) if p.get("type")=="output_text").strip()
def valid_url(u):
 try:
  p=urllib.parse.urlparse(u); return p.scheme in ("http","https") and bool(p.netloc)
 except Exception: return False
def research(sid,name,scope,since,rss_items=None):
 feed_context=""
 if rss_items:
  lines=["- ["+x["feed"]+"] "+x["title"]+" | "+x["date"]+" | "+x["url"]+" | "+x["description"] for x in rss_items]
  feed_context="\n\nMATERIA PRIMA OBLIGATORIA — TITULARES DESCARGADOS DE LOS RSS DE LAS CABECERAS PRIORITARIAS Y FUENTES VALENCIANAS. Revisa esta lista completa para detectar candidatas de esta sección; no descartes un titular solo por proceder de un RSS ni te limites a las noticias que ya aparecen en otros medios. Abre y verifica cada artículo que selecciones. Estos titulares son pistas, no hechos confirmados:\n"+"\n".join(lines)
 prompt=f"""
Investiga en la web la cobertura más completa que puedas localizar para la sección {name}.
Ventana: noticias publicadas o actualizadas durante la fecha local de la edición, con contexto de las últimas 24 horas desde {since}. Hora local actual: {dt.datetime.now(TZ).isoformat()}.
Ámbito: {scope}.
Busca activamente en varias cabeceras, no solo en agregadores. Contrasta entre otros: {SOURCES}. Los titulares de los RSS incluidos abajo son una parte central y obligatoria de la materia prima: examina todas las entradas disponibles, detecta las que correspondan a esta sección y no dejes fuera temas por no aparecer en otros medios.
Incluye todas las noticias relevantes encontradas, sin cuota ni máximo fijo. Excluye piezas triviales, publirreportajes o contenidos no verificables.{feed_context}
Agrupa coberturas del mismo acontecimiento en un dossier común; resume hechos compartidos y diferencias relevantes y conserva enlaces directos de cada medio. No dupliques una noticia porque aparezca en varias cabeceras.
No inventes titulares, fuentes, fechas, declaraciones, datos ni enlaces. No uses portadas genéricas como si fueran artículos. Omite URLs no directas o no verificables.
Devuelve SOLO JSON: {{"stories":[{{"section":"{sid}","title":"titular español","summary":"resumen sustantivo de 2-4 frases","source":"medio principal","published_at":"fecha/hora","url":"URL directa","type":"Información/Análisis/Opinión/Dato oficial/Agenda","featured":true,"coverage":[{{"source":"medio","title":"titular de ese medio","published_at":"fecha","url":"URL directa"}}]}}],"analysis":"análisis contextual en varios párrafos"}}.
featured solo para asuntos centrales de portada. Incluye la fuente principal en coverage. Si no encuentras piezas verificables, devuelve stories vacío. Sin Markdown.
"""
 r=post("https://api.openai.com/v1/responses",{"model":MODEL,"store":False,"tools":[{"type":"web_search","search_context_size":"high"}],"max_output_tokens":7000,"text":{"format":{"type":"json_object"}},"input":prompt})
 txt=response_text(r).strip()
 if not txt: raise RuntimeError("Respuesta vacía para "+sid)
 obj=json.loads(txt)
 if not isinstance(obj.get("stories"),list): raise RuntimeError("JSON sin stories: "+sid)
 return obj
def image_for(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; ElQuiosco/1.0)","Accept":"text/html"})
  with urllib.request.urlopen(req,timeout=18) as r: page=r.read(1500000).decode("utf-8","ignore")
  tags=re.findall(r"<meta\b[^>]*(?:property|name)\s*=\s*['\"]([^'\"]+)['\"][^>]*content\s*=\s*['\"]([^'\"]+)['\"][^>]*>",page,re.I)
  tags += [(b,a) for a,b in re.findall(r"<meta\b[^>]*content\s*=\s*['\"]([^'\"]+)['\"][^>]*(?:property|name)\s*=\s*['\"]([^'\"]+)['\"][^>]*>",page,re.I)]
  m={k.lower():html.unescape(v).strip() for k,v in tags}
  img=m.get("og:image") or m.get("twitter:image") or m.get("twitter:image:src")
  if img:
   img=urllib.parse.urljoin(url,img)
   if valid_url(img):
    site=m.get("og:site_name") or urllib.parse.urlparse(url).netloc
    return {"image":img,"image_alt":m.get("og:title") or "Fotografía publicada por "+site,"image_credit":site}
 except Exception as e: print("No se pudo recuperar imagen:",url,e,file=sys.stderr)
 return {"image":"","image_alt":"","image_credit":""}
def main():
 if not KEY: raise RuntimeError("Falta el secreto OPENAI_API_KEY en GitHub Actions.")
 now=dt.datetime.now(TZ); day=now.strftime("%Y-%m-%d"); since=(now-dt.timedelta(hours=24)).strftime("%Y-%m-%d %H:%M %Z")
 stories=[]; analyses=[]
 rss_items,feed_statuses=fetch_editorial_feeds()
 for sid,name,scope in SECTIONS:
  print("Buscando:",name); obj=research(sid,name,scope,since,rss_items)
  analyses.append("## "+name+"\n\n"+str(obj.get("analysis","")).strip())
  for raw in obj["stories"]:
   if not isinstance(raw,dict): continue
   title=str(raw.get("title","")).strip(); summary=str(raw.get("summary","")).strip(); url=str(raw.get("url","")).strip()
   if not title or not summary or not valid_url(url): continue
   coverage=[]; seen=set()
   for c in raw.get("coverage",[]) if isinstance(raw.get("coverage"),list) else []:
    if isinstance(c,dict) and valid_url(c.get("url","")) and c["url"] not in seen:
     coverage.append({"source":str(c.get("source","")),"title":str(c.get("title","")) or title,"published_at":str(c.get("published_at","")),"url":c["url"]}); seen.add(c["url"])
   primary={"source":str(raw.get("source","")),"title":title,"published_at":str(raw.get("published_at","")),"url":url}
   if url not in seen: coverage.insert(0,primary)
   stories.append({"section":sid,"title":title,"summary":summary,"source":primary["source"],"published_at":primary["published_at"],"url":url,"type":str(raw.get("type","Información")),"featured":bool(raw.get("featured",False)),"coverage":coverage})
  time.sleep(1)
 urls=set(); titles=set(); unique=[]
 for s in stories:
  u=s["url"].rstrip("/").lower(); t=re.sub(r"[^a-z0-9áéíóúüñ]+"," ",s["title"].lower()).strip()
  if u in urls or t in titles: continue
  urls.add(u); titles.add(t); unique.append(s)
 if not unique: raise RuntimeError("No hay noticias verificables; no se sobrescribe la edición vigente.")
 for i,s in enumerate(unique):
  s.update(image_for(s["url"]))
  if i and i%8==0: time.sleep(1)
 old={}
 if EDITION.exists():
  try: old=json.loads(EDITION.read_text(encoding="utf-8"))
  except Exception: pass
 archive=old.get("archive",[]) if isinstance(old.get("archive"),list) else []
 archive=[a for a in archive if a.get("date_iso")!=day]
 archive.insert(0,{"date":now.strftime("%-d %B %Y"),"date_iso":day,"title":f"Edición diaria · {len(unique)} noticias y dossiers","url":f"./data/archive/{day}.json"})
 data={"date":day,"updated_at":now.strftime("%H:%M"),"edition_label":f"Edición diaria · {now.strftime('%H:%M')}","stories":unique,"analysis":"\n\n".join(analyses),"archive":archive}
 DATA.mkdir(parents=True,exist_ok=True); ARCHIVE.mkdir(parents=True,exist_ok=True)
 raw=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
 EDITION.write_text(raw,encoding="utf-8"); (ARCHIVE/(day+".json")).write_text(raw,encoding="utf-8")
 print("Publicación preparada:",len(unique),"noticias/dossiers")
 for sid,_,_ in SECTIONS: print(sid,sum(1 for s in unique if s["section"]==sid))
if __name__=="__main__": main()
