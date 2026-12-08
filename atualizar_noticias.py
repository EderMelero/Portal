import json, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

BUSCAS = ["mercado do frango", "preço frango vivo", "avicultura exportação frango"]

vistos, noticias = set(), []
for q in BUSCAS:
    try:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q + " when:7d", "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raiz = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    except Exception as e:
        print("Falhou:", q, e)
        continue
    for item in raiz.iter("item"):
        titulo = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        fonte = item.findtext("source", "").strip()
        if fonte and titulo.endswith(" - " + fonte):
            titulo = titulo[:-len(fonte) - 3]
        if not titulo or titulo in vistos:
            continue
        vistos.add(titulo)
        data = parsedate_to_datetime(item.findtext("pubDate"))
        noticias.append({"titulo": titulo, "fonte": fonte, "link": link,
                         "data": data.strftime("%d/%m"), "_ts": data.timestamp()})

noticias.sort(key=lambda n: n["_ts"], reverse=True)
for n in noticias:
    del n["_ts"]

if noticias:  # só sobrescreve se achou algo
    with open("noticias.json", "w", encoding="utf-8") as f:
        json.dump(noticias[:10], f, ensure_ascii=False, indent=1)
