import json, re, html, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

try:
    from googlenewsdecoder import gnewsdecoder
except Exception:
    gnewsdecoder = None

BUSCAS = ["mercado do frango", "preço frango vivo", "avicultura exportação frango"]
UA = {"User-Agent": "Mozilla/5.0"}

def link_e_imagem(link):
    """Descobre o endereço real da matéria e a imagem de capa. Se falhar, segue sem imagem."""
    url, img = link, ""
    try:
        if gnewsdecoder:
            r = gnewsdecoder(link, interval=1)
            if r.get("status"):
                url = r["decoded_url"]
        pagina = urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=15).read(400000).decode("utf-8", "ignore")
        m = (re.search(r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]*content=["\']([^"\']+)', pagina, re.I)
             or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']og:image["\']', pagina, re.I))
        if m and m.group(1).startswith("http"):
            img = html.unescape(m.group(1))
    except Exception as e:
        print("Sem imagem:", e)
    return url, img

vistos, noticias = set(), []
for q in BUSCAS:
    try:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q + " when:7d", "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
        raiz = ET.fromstring(urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=30).read())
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
noticias = noticias[:10]
for n in noticias:
    del n["_ts"]
    n["link"], n["imagem"] = link_e_imagem(n["link"])

if noticias:
    with open("noticias.json", "w", encoding="utf-8") as f:
        json.dump(noticias, f, ensure_ascii=False, indent=1)
