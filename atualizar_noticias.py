import json, time, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

BUSCAS = ["mercado do frango avicultura", "preço do frango vivo", "exportação carne de frango"]
UA = {"User-Agent": "Mozilla/5.0"}
DIAS_MAX = 10


def baixar(url):
    req = urllib.request.Request(url, headers=UA)
    return ET.fromstring(urllib.request.urlopen(req, timeout=30).read())


def bing(q):
    url = "https://www.bing.com/news/search?" + urllib.parse.urlencode(
        {"q": q, "format": "rss", "setmkt": "pt-BR", "setlang": "pt-BR"})
    lista = []
    for item in baixar(url).iter("item"):
        d = {"titulo": "", "fonte": "", "link": "", "imagem": ""}
        pub = None
        for c in item:
            tag = c.tag.split("}")[-1]
            txt = (c.text or "").strip()
            if tag == "title":
                d["titulo"] = txt
            elif tag == "link":
                d["link"] = txt
            elif tag == "Source":
                d["fonte"] = txt
            elif tag == "Image":
                d["imagem"] = txt
            elif tag == "pubDate":
                pub = parsedate_to_datetime(txt)
        real = urllib.parse.parse_qs(urllib.parse.urlparse(d["link"]).query).get("url")
        if real:
            d["link"] = real[0]
        if d["imagem"].startswith("//"):
            d["imagem"] = "https:" + d["imagem"]
        if not d["imagem"].startswith("http"):
            d["imagem"] = ""
        if d["titulo"] and d["link"] and pub:
            d["_ts"] = pub.timestamp()
            d["data"] = pub.strftime("%d/%m")
            lista.append(d)
    return lista


def google(q):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:7d", "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
    lista = []
    for item in baixar(url).iter("item"):
        titulo = item.findtext("title", "").strip()
        fonte = item.findtext("source", "").strip()
        if fonte and titulo.endswith(" - " + fonte):
            titulo = titulo[:-len(fonte) - 3]
        pub = parsedate_to_datetime(item.findtext("pubDate"))
        lista.append({"titulo": titulo, "fonte": fonte, "link": item.findtext("link", "").strip(),
                      "imagem": "", "data": pub.strftime("%d/%m"), "_ts": pub.timestamp()})
    return lista


vistos, noticias = set(), []


def juntar(lista):
    for n in lista:
        if n["titulo"] in vistos or time.time() - n["_ts"] > DIAS_MAX * 86400:
            continue
        vistos.add(n["titulo"])
        noticias.append(n)


for q in BUSCAS:
    try:
        lista = bing(q)
        print("Bing:", q, "->", len(lista), "notícias,", sum(1 for n in lista if n["imagem"]), "com imagem")
        juntar(lista)
    except Exception as e:
        print("Bing falhou:", q, e)

if len(noticias) < 3:
    for q in BUSCAS:
        try:
            lista = google(q)
            print("Google:", q, "->", len(lista))
            juntar(lista)
        except Exception as e:
            print("Google falhou:", q, e)

noticias.sort(key=lambda n: n["_ts"], reverse=True)
noticias = noticias[:10]
for n in noticias:
    del n["_ts"]

if noticias:
    with open("noticias.json", "w", encoding="utf-8") as f:
        json.dump(noticias, f, ensure_ascii=False, indent=1)
