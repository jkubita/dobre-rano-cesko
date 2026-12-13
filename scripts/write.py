"""Napsání vydání jazykovým modelem (bezplatný tarif Gemini API).

Vstup: build/podklady.json. Výstup: build/vydani.json.
Dva průchody: 1) napsání, 2) kontrola každého bodu proti podkladům.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELY = [m for m in os.environ.get("GEMINI_MODEL", "").split(",") if m] or [
    "gemini-flash-lite-latest", "gemini-2.5-flash-lite", "gemini-flash-latest",
]

DNY = ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]

PRAVIDLA = """Jsi editor ranního newsletteru „Dobré ráno, Česko“. Píšeš česky, věcně, stručně, svěže,
bez senzací a bez vlastních názorů. Čtenář má celé vydání přečíst za 3–4 minuty.

Tvrdá pravidla:
- Používej VÝHRADNĚ fakta z dodaných podkladů. Nic nedomýšlej, nepřidávej čísla, jména ani data,
  která v podkladech nejsou. Když si nejsi jistý, bod vynech.
- Piš vlastními slovy. Nepřebírej formulace ani věty ze zdrojů.
- Žádné odkazy, URL, hashtagy ani emoji v textu.
- Každý bod je jedna až dvě krátké věty. Nezačínej body stejným slovem.
- Každá zpráva musí být konkrétní: kdo, co, kde a proč je to důležité. Když z podkladů nejde
  poznat, o co přesně jde (např. jen „jednání o dohodě skončila“ bez stran a výsledku), zprávu vynech.
- Zprávy, které uvádí víc nezávislých zdrojů, mají přednost. Bulvár a zajímavosti bez dopadu vynech.
- Očekávané události (rubriky domaci, kultura, zahranici, ekonomika, technologie, sport) jsou jen ty,
  které se podle podkladů konají DNES (datum vydání). Zprávy o tom, co se už stalo, do nich nepatří,
  s výjimkou sportu, kde smí být i noční výsledky.
- Rubrika „ekonomika“ zahrnuje i praktické termíny osobních financí (poslední den pro daňové přiznání,
  splatnost daní, den účinnosti nové daně nebo sazby). Ty dej na začátek.
- „technologie“ jen pokud téma nepatří do jiné rubriky.
- Když pro rubriku nejsou podklady, vrať prázdný seznam. Je to lepší než vymýšlet.
- Zahraničí: přednost mají EU a evropské instituce, pak zbytek světa. Plánovaná jednání EU na dnešek
  hledej hlavně v podkladech „evropa_vyhled“ (články, které je ohlašují předem).
- „uvod“ = souvislý text 70–120 slov: co se stalo mezi 23:00 a 6:00 (jen z podkladů „noc“), od nejdůležitějšího.
  Když se v noci nic podstatného nestalo, napiš to krátce a klidně.
- „pocasi“ = 1–2 věty pro celou ČR z dat o počasí (rozpětí teplot, srážky, vítr jen když je silný).
- „predmet“ = předmět e-mailu, max. 70 znaků, nejdůležitější noční zpráva nebo událost dne.
"""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "predmet": {"type": "STRING"},
        "uvod": {"type": "STRING"},
        "domaci": {"type": "ARRAY", "items": {"type": "STRING"}},
        "kultura": {"type": "ARRAY", "items": {"type": "STRING"}},
        "zahranici": {"type": "ARRAY", "items": {"type": "STRING"}},
        "ekonomika": {"type": "ARRAY", "items": {"type": "STRING"}},
        "technologie": {"type": "ARRAY", "items": {"type": "STRING"}},
        "sport": {"type": "ARRAY", "items": {"type": "STRING"}},
        "pocasi": {"type": "STRING"},
    },
    "required": ["predmet", "uvod", "domaci", "kultura", "zahranici", "ekonomika",
                 "technologie", "sport", "pocasi"],
}


def gemini(prompt: str) -> dict:
    klic = os.environ["GEMINI_API_KEY"]
    telo = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
            "responseSchema": SCHEMA,
        },
    }
    posledni = None
    for model in MODELY:
        for pokus in range(3):
            try:
                r = requests.post(API.format(model=model), json=telo, timeout=180,
                                  headers={"x-goog-api-key": klic})
                if r.status_code in (429, 500, 503):
                    posledni = f"{model}: HTTP {r.status_code}"
                    time.sleep(20 * (pokus + 1))
                    continue
                r.raise_for_status()
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                print(f"Model: {model}")
                return json.loads(text)
            except requests.HTTPError as ex:
                posledni = f"{model}: {ex} {r.text[:300]}"
                break  # tento model nejde (např. neexistuje), zkusíme další
            except (KeyError, ValueError) as ex:
                posledni = f"{model}: nečitelná odpověď {ex}"
                time.sleep(5)
    raise RuntimeError(f"Gemini selhal: {posledni}")


def main():
    podklady = json.loads((ROOT / "build/podklady.json").read_text(encoding="utf-8"))
    import datetime as dt
    datum = dt.date.fromisoformat(podklady["datum"])
    hlavicka = (f"Datum vydání: {DNY[datum.weekday()]} {datum.day}. {datum.month}. {datum.year}.\n"
                f"Okno noci: {podklady['okno_noci'][0]} až {podklady['okno_noci'][1]}.\n")
    data = json.dumps({k: v for k, v in podklady.items() if k != "chyby"}, ensure_ascii=False)

    navrh = gemini(PRAVIDLA + "\n" + hlavicka + "\nPODKLADY (JSON):\n" + data +
                   "\n\nNapiš vydání podle schématu.")

    kontrola = gemini(
        PRAVIDLA + "\n" + hlavicka +
        "\nJsi kontrolor faktů. Níže je návrh vydání a podklady. Projdi každou větu návrhu. "
        "Vše, co nemá oporu v podkladech, má špatné datum nebo čas, nebo opisuje formulaci zdroje, "
        "oprav nebo odstraň. Nic nového nepřidávej. Vrať opravené vydání ve stejném schématu."
        "\n\nNÁVRH:\n" + json.dumps(navrh, ensure_ascii=False) +
        "\n\nPODKLADY (JSON):\n" + data
    )
    kontrola["datum"] = podklady["datum"]
    kontrola["pocasi_data"] = podklady.get("pocasi", [])
    (ROOT / "build/vydani.json").write_text(json.dumps(kontrola, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    print("Předmět:", kontrola.get("predmet"))


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:  # noqa: BLE001
        print("CHYBA:", ex)
        sys.exit(1)
