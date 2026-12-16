"""Sběr podkladů pro ranní vydání.

Výstup: build/podklady.json se strukturovanými fakty (titulky, perexy, kalendáře,
počasí). Žádný zdroj není povinný – co selže, zapíše se do seznamu chyb.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import feedparser
import requests
from bs4 import BeautifulSoup

PRAHA = ZoneInfo("Europe/Prague")
ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "DobreRanoCesko/1.0 (+https://github.com/jkubita/dobre-rano-cesko)"}
TIMEOUT = 20


def okno_noci(dnes: dt.date):
    """23:00 předchozího dne – 6:00 dnešního dne, pražský čas."""
    zacatek = dt.datetime.combine(dnes - dt.timedelta(days=1), dt.time(23, 0), PRAHA)
    konec = dt.datetime.combine(dnes, dt.time(6, 0), PRAHA)
    return zacatek, konec


def cisty_text(html: str, limit: int = 400) -> str:
    if not html or "<" not in html:
        text = html or ""
    else:
        text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text[:limit]


def stahni(url: str) -> requests.Response:
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return r


def rss(zdroje, od=None, do=None, max_polozek=40, chyby=None):
    polozky = []
    for z in zdroje:
        try:
            feed = feedparser.parse(stahni(z["url"]).content)
            pocet = 0
            for e in feed.entries:
                cas = None
                for klic in ("published_parsed", "updated_parsed"):
                    if e.get(klic):
                        cas = dt.datetime(*e[klic][:6], tzinfo=dt.timezone.utc).astimezone(PRAHA)
                        break
                if od and (cas is None or cas < od):
                    continue
                if do and cas and cas > do:
                    continue
                polozky.append({
                    "zdroj": z["name"],
                    "cas": cas.strftime("%Y-%m-%d %H:%M") if cas else None,
                    "titulek": cisty_text(e.get("title", ""), 200),
                    "perex": cisty_text(e.get("summary", ""), 300),
                })
                pocet += 1
                if pocet >= max_polozek:
                    break
        except Exception as ex:  # noqa: BLE001
            if chyby is not None:
                chyby.append(f"{z['name']}: {ex}")
    return polozky


PROHLIZEC = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept": "text/calendar,*/*"}


def stahni_ics(url: str, rok: int) -> str:
    """ČSÚ někdy vrací 404 na adresu bez ročníku nebo pro neznámého klienta – zkusí varianty."""
    oddel = "&" if "?" in url else "?"
    varianty = [url, f"{url}{oddel}rocnik={rok}", f"{url}{oddel}rocnik={rok}&jazyk=cs"]
    posledni = None
    for adresa in varianty:
        for hlavicky in (UA, PROHLIZEC):
            try:
                r = requests.get(adresa, headers=hlavicky, timeout=TIMEOUT)
                if r.ok and "BEGIN:VCALENDAR" in r.text:
                    return r.text
                posledni = f"{r.status_code} pro {adresa}"
            except requests.RequestException as ex:
                posledni = str(ex)
    raise RuntimeError(f"kalendář nedostupný ({posledni})")


def ics_dnes(zdroje, dnes: dt.date, chyby):
    """Minimalistické čtení iCal: vrátí události, které začínají dnes."""
    vysledek = []
    for z in zdroje:
        try:
            text = stahni_ics(z["url"], dnes.year)
            text = re.sub(r"\r?\n[ \t]", "", text)  # rozbalení zalomených řádků
            for blok in text.split("BEGIN:VEVENT")[1:]:
                pole = {}
                for radek in blok.splitlines():
                    if ":" in radek:
                        klic, hodnota = radek.split(":", 1)
                        pole[klic.split(";")[0]] = hodnota
                start = pole.get("DTSTART", "")[:8]
                if start == dnes.strftime("%Y%m%d"):
                    popis = pole.get("SUMMARY") or pole.get("DESCRIPTION", "")
                    popis = popis.replace("\\n", " ").replace("\\,", ",")
                    vysledek.append({"zdroj": z["name"], "rubrika": z["rubrika"], "udalost": popis[:300]})
        except Exception as ex:  # noqa: BLE001
            chyby.append(f"{z['name']}: {ex}")
    return vysledek


def stranky(zdroje, chyby, limit=12000):
    """Text stránek s kalendáři; datum dne z nich vybere až jazykový model."""
    vysledek = []
    for z in zdroje:
        try:
            soup = BeautifulSoup(stahni(z["url"]).text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            hlavni = soup.find("main") or soup.body or soup
            text = re.sub(r"\s+", " ", hlavni.get_text(" ", strip=True))
            vysledek.append({"zdroj": z["name"], "rubrika": z["rubrika"], "text": text[:limit]})
        except Exception as ex:  # noqa: BLE001
            chyby.append(f"{z['name']}: {ex}")
    return vysledek


def vyhled_claude(dnes: dt.date, chyby):
    """Výhled dne, který každé ráno v ~5:15 sestaví naplánovaná úloha v Claude (vyhled/YYYY-MM-DD.json)."""
    soubor = ROOT / "vyhled" / f"{dnes.isoformat()}.json"
    if not soubor.exists():
        chyby.append("Výhled od Claude na dnešek nedorazil")
        return []
    try:
        data = json.loads(soubor.read_text(encoding="utf-8"))
        return data.get("udalosti", [])
    except Exception as ex:  # noqa: BLE001
        chyby.append(f"Výhled od Claude: {ex}")
        return []


ZEME = {"USD": "USA", "EUR": "eurozóna", "GBP": "Británie", "CNY": "Čína", "JPY": "Japonsko", "CHF": "Švýcarsko"}


def ekonomicky_kalendar(url, dnes: dt.date, chyby):
    """Dnešní makroekonomické události s vysokým či středním dopadem (USA, eurozóna, …)."""
    if not url:
        return []
    try:
        vysledek = []
        for u in stahni(url).json():
            cas = dt.datetime.fromisoformat(u["date"]).astimezone(PRAHA)
            if cas.date() != dnes or u.get("impact") not in ("High", "Medium") or u.get("country") not in ZEME:
                continue
            vysledek.append({"cas": cas.strftime("%H:%M"), "zeme": ZEME[u["country"]], "udalost": u.get("title"),
                             "dopad": u.get("impact"), "odhad": u.get("forecast"), "minule": u.get("previous")})
        return vysledek
    except Exception as ex:  # noqa: BLE001
        chyby.append(f"Ekonomický kalendář: {ex}")
        return []


MESICE_2P = ["ledna", "února", "března", "dubna", "května", "června", "července", "srpna",
             "září", "října", "listopadu", "prosince"]


def ocekavane_deni_ct24(dnes: dt.date, chyby):
    """Ranní přehled ČT24 „O čem plánujeme informovat v … <den>. <měsíce>“ – jen pokud je na dnešek."""
    tema = "https://ct24.ceskatelevize.cz/tema/ocekavane-deni-90372"
    hledane = f"{dnes.day}. {MESICE_2P[dnes.month - 1]}"
    try:
        soup = BeautifulSoup(stahni(tema).text, "html.parser")
        odkazy = []
        for a in soup.find_all("a", href=True):
            t = a.get_text(" ", strip=True)
            if "plánujeme informovat" in t.lower():
                odkazy.append((t, requests.compat.urljoin(tema, a["href"])))
        # stálý článek, který redakce každé ráno přepisuje
        odkazy.append(("stálý článek", "https://ct24.ceskatelevize.cz/clanek/media/o-cem-planujeme-informovat-347173"))
        for titulek, url in odkazy:
            clanek = BeautifulSoup(stahni(url).text, "html.parser")
            nadpis = clanek.find("h1")
            nadpis = nadpis.get_text(" ", strip=True) if nadpis else titulek
            if hledane not in nadpis:
                continue
            for tag in clanek(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            telo = clanek.find("article") or clanek.find("main") or clanek
            text = re.sub(r"\s+", " ", telo.get_text(" ", strip=True))
            return {"zdroj": "ČT24 – O čem plánujeme informovat", "nadpis": nadpis, "text": text[:8000]}
        chyby.append(f"ČT24 očekávané dění: přehled na {hledane} zatím nevyšel")
    except Exception as ex:  # noqa: BLE001
        chyby.append(f"ČT24 očekávané dění: {ex}")
    return None


WMO = {
    0: "jasno", 1: "skoro jasno", 2: "polojasno", 3: "zataženo", 45: "mlha", 48: "mlha s námrazou",
    51: "slabé mrholení", 53: "mrholení", 55: "silné mrholení", 56: "mrznoucí mrholení", 57: "mrznoucí mrholení",
    61: "slabý déšť", 63: "déšť", 65: "silný déšť", 66: "mrznoucí déšť", 67: "mrznoucí déšť",
    71: "slabé sněžení", 73: "sněžení", 75: "silné sněžení", 77: "sněhová zrna",
    80: "přeháňky", 81: "přeháňky", 82: "silné přeháňky", 85: "sněhové přeháňky", 86: "sněhové přeháňky",
    95: "bouřky", 96: "bouřky s kroupami", 99: "bouřky s kroupami",
}


def pocasi(mista, chyby):
    vysledek = []
    for m in mista:
        try:
            r = stahni(
                "https://api.open-meteo.com/v1/forecast"
                f"?latitude={m['lat']}&longitude={m['lon']}"
                "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,sunrise,sunset"
                "&timezone=Europe%2FPrague&forecast_days=1"
            ).json()["daily"]
            vysledek.append({
                "misto": m["name"],
                "pocasi": WMO.get(r["weather_code"][0], "proměnlivo"),
                "min": round(r["temperature_2m_min"][0]),
                "max": round(r["temperature_2m_max"][0]),
                "srazky_pravdepodobnost": r["precipitation_probability_max"][0],
                "vitr_max_kmh": round(r["wind_speed_10m_max"][0]),
                "vychod": r["sunrise"][0][-5:],
                "zapad": r["sunset"][0][-5:],
            })
        except Exception as ex:  # noqa: BLE001
            chyby.append(f"Počasí {m['name']}: {ex}")
    return vysledek


def main():
    dnes = dt.datetime.now(PRAHA).date()
    if len(sys.argv) > 1:
        dnes = dt.date.fromisoformat(sys.argv[1])
    cfg = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    od, do = okno_noci(dnes)
    chyby = []
    podklady = {
        "datum": dnes.isoformat(),
        "okno_noci": [od.isoformat(), do.isoformat()],
        "noc": rss(cfg["noc_rss"], od, do, chyby=chyby),
        "technologie": rss(cfg["tech_rss"], do - dt.timedelta(hours=24), do, max_polozek=15, chyby=chyby),
        "vyhled_claude": vyhled_claude(dnes, chyby),
        "cnb_dnes": [u for u in json.loads((ROOT / "data/cnb_kalendar.json").read_text(encoding="utf-8"))["udalosti"]
                     if u["datum"] == dnes.isoformat()],
        "ocekavane_deni": ocekavane_deni_ct24(dnes, chyby),
        "ekonomicky_kalendar_svet": ekonomicky_kalendar(cfg.get("ekonomicky_kalendar"), dnes, chyby),
        "ctk_rubriky_24h": rss(cfg.get("ctk_rubriky", []), do - dt.timedelta(hours=24), do, max_polozek=15, chyby=chyby),
        "evropa_vyhled": rss(cfg.get("evropa_rss", []), do - dt.timedelta(hours=36), do, max_polozek=15, chyby=chyby),
        "sport": rss(cfg["sport_rss"], do - dt.timedelta(hours=24), do, max_polozek=20, chyby=chyby),
        "kalendare": ics_dnes(cfg["kalendare_ics"], dnes, chyby),
        "stranky": stranky(cfg["stranky"], chyby),
        "pocasi": pocasi(cfg["pocasi_mista"], chyby),
        "chyby": chyby,
    }
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    (out / "podklady.json").write_text(json.dumps(podklady, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Noc: {len(podklady['noc'])} položek, tech {len(podklady['technologie'])}, "
          f"sport {len(podklady['sport'])}, kalendáře {len(podklady['kalendare'])}, "
          f"stránky {len(podklady['stranky'])}, počasí {len(podklady['pocasi'])}")
    for c in chyby:
        print("CHYBA:", c)


if __name__ == "__main__":
    main()
