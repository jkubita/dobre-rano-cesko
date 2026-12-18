"""Napsání vydání jazykovým modelem (bezplatný tarif Gemini API).

Vstup: build/podklady.json. Výstup: build/vydani.json.
Dva průchody: 1) napsání, 2) kontrola každého bodu proti podkladům.
Každá očekávaná událost nese rubriku a příznak „děje se dnes“; zařazení a vyřazení
minulých událostí pak dělá kód, ne model.
"""
import datetime as dt
import json
import re
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELY = [m for m in os.environ.get("GEMINI_MODEL", "").split(",") if m] or [
    "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-2.5-flash-lite",
]

DNY = ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]
RUBRIKY = ["domaci", "zahranici", "ekonomika", "technologie", "sport"]

PRAVIDLA = """Jsi editor ranního newsletteru „Dobré ráno, Česko“. Píšeš česky, věcně, stručně, svěže,
bez senzací a bez vlastních názorů. Čtenář má celé vydání přečíst za 3–4 minuty.

Vydání má dvě zcela oddělené části:

A) „uvod“ – CO SE STALO v noci mezi 23:00 a 6:00. Stroze a zpravodajsky: 3–5 krátkých vět,
   celkem 40–70 slov, jen z podkladů „noc“, od nejdůležitějšího. Každá věta = jedna zpráva
   (kdo, co, výsledek). Žádný úvod typu „V noci se odehrálo několik událostí“, žádné spojky
   „mezitím“, „na mezinárodním poli“, žádné hodnocení ani přívlastky navíc.
   Když se v noci nic podstatného nestalo, napiš to jednou větou.

B) „udalosti“ – CO SE TEPRVE STANE DNES (datum vydání). Jsou to plánovaná jednání, zasedání, hlasování,
   tiskové konference, soudy, summity, zveřejnění statistik, termíny a účinnost předpisů, premiéry,
   zápasy a závody, které se konají dnes. HLAVNÍ zdroj je „vyhled_claude“: ověřený seznam dnešních
   událostí sestavený z oficiálních webů (vláda, Hrad, parlament, ČNB, ČSÚ, ministerstva, soudy, EU,
   sport). Jeho události se do vydání přidají AUTOMATICKY všechny – ty je do „udalosti“ NEZAPISUJ.
   Do „udalosti“ dej jen další dnešní události z ostatních podkladů, které ve „vyhled_claude“ chybí.
   Doplňkové zdroje: „cnb_dnes“, „ocekavane_deni“ (přehled ČT24), „stranky“, „kalendare“, „evropa_vyhled“.
   - Událost, která UŽ PROBĚHLA (zemětřesení, nehoda, výsledek zápasu, vítězství, zveřejněná studie,
     včerejší jednání), sem NEPATŘÍ, ani když je důležitá. Smí sem jen tehdy, když podklady výslovně
     uvádějí, co se kvůli ní děje DNES (např. „vláda dnes projedná…“, „soud dnes rozhodne…“),
     a bod pak popisuje právě to dnešní dění.
   - Sport: jen zápasy a závody, které se hrají či jedou DNES. Žádné výsledky.
   - U každé události vyplň:
       rubrika: domaci (politika, justice, společnost, kultura v ČR), ekonomika (makrodata, firmy, trhy,
                a hlavně praktické termíny osobních financí: daňová přiznání, splatnosti, účinnost nových
                daní a sazeb), zahranici (přednost EU a evropské instituce, pak svět), technologie (jen
                skutečně technologické téma: IT, AI, internet, vesmír, vědecko-technické novinky;
                bezpečnost, terorismus ani politika sem nepatří), sport
       cas: čas začátku „HH:MM“, jen když je v podkladech, jinak prázdný řetězec
       deje_se_dnes: true jen když podklady potvrzují, že se to koná dnes; jinak false
   - Neopakuj v událostech nic, co už je v úvodu.
   - Buď důkladný: projdi VŠECHNY podklady s výhledem a zařaď každou událost dne, která má celostátní
     nebo širší význam (jednání vlády a jeho hlavní body, program prezidenta, Sněmovna a Senát, soudy
     ve významných kauzách, zveřejnění statistik ČSÚ a údajů ČNB, NKÚ, tiskové konference ministerstev,
     významné kulturní události, zápasy české reprezentace a předních klubů). Rozumný cíl je 4–8 bodů
     v rubrice „domaci“ a 3–6 ve „zahranici“, pokud to podklady dovolí. Drobné lokální akce vynech.
   - Pro světovou ekonomiku použij „ekonomicky_kalendar_svet“ (zveřejnění dat a rozhodnutí centrálních
     bank v USA, eurozóně, Británii, Číně); uváděj jen události s vysokým dopadem.

Tvrdá pravidla:
- Používej VÝHRADNĚ fakta z dodaných podkladů. Nic nedomýšlej, nepřidávej čísla, jména ani data,
  která v podkladech nejsou. Když si nejsi jistý, bod vynech. Prázdná rubrika je lepší než vymyšlená.
- Piš vlastními slovy. Nepřebírej formulace ani věty ze zdrojů.
- Žádné odkazy, URL, hashtagy ani emoji v textu.
- Každý bod je jedna až dvě krátké věty, konkrétní: kdo, co, kde. Nejasné zprávy vynech.
- Bulvár, celebrity a zajímavosti bez dopadu vynech.
- „pocasi“ = 1–2 věty pro celou ČR z dat o počasí (rozpětí teplot, srážky, vítr jen když je silný).
- „predmet“ = předmět e-mailu, max. 70 znaků, nejdůležitější noční zpráva nebo událost dne.
"""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "predmet": {"type": "STRING"},
        "uvod": {"type": "STRING"},
        "udalosti": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "rubrika": {"type": "STRING", "enum": RUBRIKY},
                    "cas": {"type": "STRING"},
                    "text": {"type": "STRING"},
                    "deje_se_dnes": {"type": "BOOLEAN"},
                },
                "required": ["rubrika", "cas", "text", "deje_se_dnes"],
            },
        },
        "pocasi": {"type": "STRING"},
    },
    "required": ["predmet", "uvod", "udalosti", "pocasi"],
}


def gemini(prompt: str, schema: dict | None = None) -> dict:
    klic = os.environ["GEMINI_API_KEY"]
    telo = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "responseSchema": schema or SCHEMA,
        },
    }
    posledni = None
    for model in MODELY:
        for pokus in range(3):
            try:
                r = requests.post(API.format(model=model), json=telo, timeout=300,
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
            except requests.RequestException as ex:  # timeout, výpadek spojení
                posledni = f"{model}: {ex}"
                print("Varování:", posledni)
                time.sleep(10)
    raise RuntimeError(f"Gemini selhal: {posledni}")


def _slova(t: str) -> set:
    return {w for w in re.findall(r"\w+", t.lower()) if len(w) > 3}


def _duplicita(text: str, ostatni: list) -> bool:
    a = _slova(text)
    for b in ostatni:
        b = _slova(b)
        if a and b and len(a & b) / min(len(a), len(b)) >= 0.5:
            return True
    return False


POCASI_RE = re.compile(r"°C|předpověď počasí|\bpočasí\b|zataženo|zatažený|polojasn|mrznoucí|srážk|"
                       r"sněžen|náledí|nárazech", re.I)
SCHEMA_RUBRIKY = {"type": "OBJECT", "properties": {r: {"type": "ARRAY", "items": {"type": "STRING"}}
                                                    for r in RUBRIKY}, "required": RUBRIKY}


def bez_pocasi(rubriky: dict) -> dict:
    """Počasí má vlastní blok na konci – z rubrik ho vyřadí."""
    return {r: [t for t in body if len(POCASI_RE.findall(t)) < 2 and "°C" not in t]
            for r, body in rubriky.items()}


def sloucit_temata(rubriky: dict) -> dict:
    """Jedno téma = jeden bod. Když se nepodaří, vrátí rubriky beze změny."""
    try:
        vysledek = gemini(
            "Jsi editor ranního newsletteru. Níže jsou body v rubrikách (JSON). Uprav je takto:\n"
            "- Každé téma smí být v CELÉM vydání jen jednou. Body o stejné osobě, výročí, kauze, akci "
            "nebo jednání (i napříč rubrikami) sluč do jednoho bodu v nejvhodnější rubrice, nejvýš dvě věty. "
            "Čas ponech na začátku ve tvaru „HH:MM – “ (u sloučeného bodu čas první akce, nebo žádný).\n"
            "- Body o počasí vynech úplně.\n"
            "- Nic nepřidávej a nevymýšlej, fakta, jména, čísla a časy přebírej přesně. Pořadí jinak neměň.\n\n"
            + json.dumps(rubriky, ensure_ascii=False), SCHEMA_RUBRIKY)
        puvodne = sum(len(v) for v in rubriky.values())
        nove = sum(len(vysledek.get(r) or []) for r in RUBRIKY)
        if not nove or nove < puvodne * 0.4:
            print(f"Varování: slučování vrátilo podezřele málo bodů ({nove}/{puvodne}), ponechávám původní.")
            return rubriky
        print(f"Slučování témat: {puvodne} → {nove} bodů")
        return {r: [t.strip() for t in (vysledek.get(r) or []) if t and t.strip()][:15] for r in RUBRIKY}
    except Exception as ex:  # noqa: BLE001
        print("Varování: slučování témat selhalo:", ex)
        return rubriky


def kalendar_dne(datum: str) -> dict:
    """Svátek a významné dny z výhledu od Claude (nepovinné)."""
    try:
        data = json.loads((ROOT / "vyhled" / f"{datum}.json").read_text(encoding="utf-8"))
        k = data.get("kalendar") or {}
        return {"svatek": (k.get("svatek") or "").strip(),
                "dny": [d.strip() for d in (k.get("dny") or []) if d and d.strip()][:3]}
    except Exception:  # noqa: BLE001
        return {}


def do_rubrik(vysledek: dict, vyhled: list | None = None) -> dict:
    """Roztřídí události do rubrik; co se dnes neděje, vyřadí."""
    rubriky = {r: [] for r in RUBRIKY}
    vyrazeno = []
    # 1) všechny události z výhledu od Claude, seřazené podle času
    for u in sorted(vyhled or [], key=lambda x: (x.get("cas") or "99:99")):
        text = (u.get("text") or "").strip()
        if text and u.get("rubrika") in rubriky:
            cas = (u.get("cas") or "").strip()
            rubriky[u["rubrika"]].append(f"{cas} – {text}" if len(cas) == 5 and cas[2] == ":" else text)
    z_vyhledu = [t for r in rubriky.values() for t in r]
    # 2) doplňky od Gemini, pokud nejsou duplicitní
    for u in vysledek.get("udalosti") or []:
        text = (u.get("text") or "").strip()
        if not text:
            continue
        if not u.get("deje_se_dnes") or u.get("rubrika") not in rubriky:
            vyrazeno.append(text)
            continue
        if _duplicita(text, z_vyhledu):
            continue
        cas = (u.get("cas") or "").strip()
        rubriky[u["rubrika"]].append(f"{cas} – {text}" if len(cas) == 5 and cas[2] == ":" else text)
    for r in rubriky:
        rubriky[r] = rubriky[r][:15]
    for t in vyrazeno:
        print("Vyřazeno (neděje se dnes):", t)
    return rubriky


def nouzove(podklady: dict) -> dict:
    """Vydání bez jazykového modelu: výhled od Claude je už napsaný česky, počasí se složí z dat."""
    p = podklady.get("pocasi") or []
    pocasi = ""
    if p:
        mn = min(x["min"] for x in p)
        mx = max(x["max"] for x in p)
        pocasi = f"Teploty v Česku se dnes budou pohybovat od {mn} do {mx} °C."
    return {
        "predmet": "Dobré ráno, Česko – co nás dnes čeká",
        "uvod": "Noční přehled se dnes nepodařilo automaticky sestavit. Níže najdete, co nás dnes čeká.",
        "udalosti": [],
        "pocasi": pocasi,
    }


def main():
    podklady = json.loads((ROOT / "build/podklady.json").read_text(encoding="utf-8"))
    datum = dt.date.fromisoformat(podklady["datum"])
    hlavicka = (f"Datum vydání: {DNY[datum.weekday()]} {datum.day}. {datum.month}. {datum.year}.\n"
                f"Okno noci: {podklady['okno_noci'][0]} až {podklady['okno_noci'][1]}.\n")
    data = json.dumps({k: v for k, v in podklady.items() if k != "chyby"}, ensure_ascii=False)

    try:
        navrh = gemini(PRAVIDLA + "\n" + hlavicka + "\nPODKLADY (JSON):\n" + data +
                       "\n\nNapiš vydání podle schématu.")
    except Exception as ex:  # noqa: BLE001
        print("CHYBA psaní, posílám nouzové vydání:", ex)
        navrh = nouzove(podklady)
        kontrola = navrh
    else:
        try:
            kontrola = gemini(
                PRAVIDLA + "\n" + hlavicka +
                "\nJsi kontrolor. Níže je návrh vydání a podklady. Projdi každou větu a každou událost:\n"
                "1. Nemá-li oporu v podkladech, má špatné datum nebo čas, nebo opisuje formulaci zdroje, oprav ji nebo odstraň.\n"
                "2. U každé události ověř, že se opravdu koná DNES a ještě neproběhla. Pokud už proběhla "
                "(výsledek, neštěstí, zveřejněná zpráva), nastav deje_se_dnes na false.\n"
                "3. Ověř rubriku; technologie jen pro skutečně technologická témata, jinak rubriku oprav.\n"
                "4. Odstraň události, které jen opakují úvod.\n"
                "Nic nového nepřidávej. Vrať opravené vydání ve stejném schématu."
                "\n\nNÁVRH:\n" + json.dumps(navrh, ensure_ascii=False) +
                "\n\nPODKLADY (JSON):\n" + data
            )
        except Exception as ex:  # noqa: BLE001
            print("Varování: kontrola selhala, použiji návrh bez kontroly:", ex)
            kontrola = navrh

    vydani = {
        "datum": podklady["datum"],
        "predmet": kontrola.get("predmet"),
        "uvod": kontrola.get("uvod"),
        **bez_pocasi(sloucit_temata(bez_pocasi(do_rubrik(kontrola, podklady.get("vyhled_claude"))))),
        "pocasi": kontrola.get("pocasi"),
        "pocasi_data": podklady.get("pocasi", []),
        "kalendar": kalendar_dne(podklady["datum"]),
    }
    (ROOT / "build/vydani.json").write_text(json.dumps(vydani, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    print("Předmět:", vydani.get("predmet"))
    for r in RUBRIKY:
        print(f"{r}: {len(vydani[r])}")


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:  # noqa: BLE001
        print("CHYBA:", ex)
        sys.exit(1)
