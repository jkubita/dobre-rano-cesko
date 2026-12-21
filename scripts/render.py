"""Sestavení e-mailu a webu z build/vydani.json.

Výstupy:
  build/email.html          – HTML e-mailu (tabulky + inline styly kvůli poštovním klientům)
  docs/index.html           – poslední vydání na webu
  docs/vydani/YYYY-MM-DD.html – archiv
  docs/feed.xml             – RSS kanál
"""
import datetime as dt
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
WEB = "https://jkubita.github.io/dobre-rano-cesko/"

DNY = ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]
MESICE = ["ledna", "února", "března", "dubna", "května", "června", "července", "srpna",
          "září", "října", "listopadu", "prosince"]

NOC = "#18213d"
SVITANI = ["#18213d", "#3b2f63", "#8a3f6b", "#d9634a", "#f29a3f", "#f7c548"]
TEXT = "#1f2430"
SEDA = "#6b7280"
AKCENT = "#d9634a"
PISMO = "Georgia, 'Times New Roman', serif"
BEZPATKOVE = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

RUBRIKY = [
    ("domaci", "Česko", "🇨🇿"),
    ("zahranici", "Svět", "🌍"),
    ("ekonomika", "Ekonomika a finance", "💰"),
    ("technologie", "Technologie", "💡"),
    ("sport", "Sport", "⚽"),
]


def e(t) -> str:
    return html.escape("" if t is None else str(t))


def datum_text(d: dt.date) -> str:
    return f"{DNY[d.weekday()].capitalize()} {d.day}. {MESICE[d.month - 1]} {d.year}"


def pruh_svitani() -> str:
    bunky = "".join(f'<td style="background:{c};height:6px;font-size:0;line-height:0;">&nbsp;</td>'
                    for c in SVITANI)
    return f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>{bunky}</tr></table>'


def telo(v: dict, email: bool) -> str:
    d = dt.date.fromisoformat(v["datum"])
    pocasi_data = v.get("pocasi_data") or []
    slunce = ""
    if pocasi_data and pocasi_data[0].get("vychod"):
        p = pocasi_data[0]
        slunce = f"Slunce v Praze vychází v {e(p['vychod'])} a zapadá v {e(p['zapad'])}"
    kal = v.get("kalendar") or {}
    kal_casti = ([f"Svátek má {e(kal['svatek'])}"] if kal.get("svatek") else []) + [e(d) for d in kal.get("dny") or []]
    kalendar = (f'<div style="font-family:{BEZPATKOVE};font-size:13px;color:#f7c548;margin-top:4px;">'
                f'{" · ".join(kal_casti)}</div>') if kal_casti else ""

    casti = []
    # Hlavička – noc
    casti.append(f"""
<tr><td style="background:{NOC};padding:28px 28px 18px 28px;">
  <div style="font-family:{BEZPATKOVE};font-size:12px;letter-spacing:2px;color:#aab3d6;text-transform:uppercase;">{e(datum_text(d))}</div>
  <div style="font-family:{PISMO};font-size:32px;line-height:38px;color:#ffffff;margin-top:6px;">Dobré ráno, Česko</div>
  <div style="font-family:{BEZPATKOVE};font-size:13px;color:#aab3d6;margin-top:6px;">{slunce}</div>
  {kalendar}
</td></tr>
<tr><td style="background:{NOC};padding:6px 28px 26px 28px;">
  <div style="font-family:{BEZPATKOVE};font-size:13px;font-weight:bold;letter-spacing:1px;color:#f7c548;text-transform:uppercase;">☾ Co se stalo, když jste spali</div>
  <div style="font-family:{PISMO};font-size:17px;line-height:27px;color:#eef0f8;margin-top:10px;">{e(v.get('uvod'))}</div>
</td></tr>
<tr><td>{pruh_svitani()}</td></tr>""")

    # Rubriky
    for klic, nazev, ikona in RUBRIKY:
        body = [b for b in (v.get(klic) or []) if b and b.strip()]
        if not body:
            continue
        polozky = "".join(
            f'<tr><td valign="top" style="width:18px;color:{AKCENT};font-family:{BEZPATKOVE};font-size:16px;line-height:25px;">•</td>'
            f'<td style="font-family:{PISMO};font-size:16px;line-height:25px;color:{TEXT};padding-bottom:8px;">{e(b)}</td></tr>'
            for b in body)
        casti.append(f"""
<tr><td style="padding:22px 28px 4px 28px;">
  <div style="font-family:{BEZPATKOVE};font-size:13px;font-weight:bold;letter-spacing:1px;color:{AKCENT};text-transform:uppercase;border-bottom:1px solid #f0e2d8;padding-bottom:6px;margin-bottom:10px;">{ikona}&nbsp; {e(nazev)}</div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0">{polozky}</table>
</td></tr>""")

    # Počasí
    mesta = "".join(
        f'<td align="center" style="font-family:{BEZPATKOVE};font-size:12px;color:{SEDA};padding:6px 2px;">'
        f'{e(p["misto"])}<br><span style="font-size:16px;color:{TEXT};font-weight:bold;">{e(p["min"])}°/{e(p["max"])}°</span></td>'
        for p in pocasi_data[:6])
    casti.append(f"""
<tr><td style="padding:22px 28px 16px 28px;">
  <div style="background:#fdf4e3;border-radius:10px;padding:16px 18px;">
    <div style="font-family:{BEZPATKOVE};font-size:13px;font-weight:bold;letter-spacing:1px;color:{AKCENT};text-transform:uppercase;">☀ Za oknem</div>
    <div style="font-family:{PISMO};font-size:16px;line-height:25px;color:{TEXT};margin-top:8px;">{e(v.get('pocasi'))}</div>
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:8px;"><tr>{mesta}</tr></table>
  </div>
</td></tr>""")

    casti.append(f"""
<tr><td align="center" style="padding:4px 28px 26px 28px;font-family:{PISMO};font-size:20px;line-height:28px;color:{TEXT};">
  Užijte si dobrý den.
</td></tr>""")

    odhlaseni = ('<br><a href="{{ unsubscribe }}" style="color:#9aa0ad;">Odhlásit odběr</a>' if email else
                 f'<br><a href="{WEB}odber.html" style="color:{AKCENT};font-weight:bold;">Přihlásit k odběru</a>'
                 f' · <a href="{WEB}" style="color:#9aa0ad;">Archiv vydání</a>')
    casti.append(f"""
<tr><td>{pruh_svitani()}</td></tr>
<tr><td style="padding:18px 28px 28px 28px;font-family:{BEZPATKOVE};font-size:12px;line-height:18px;color:#9aa0ad;">
  Dobré ráno, Česko vychází každý den v 6:30. Vydání sestavuje s pomocí Claude AI redaktor Jan Kubita.
  Počasí: Open-Meteo (CC BY 4.0).{odhlaseni}
</td></tr>""")

    return f"""<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f3efe9;">
<tr><td align="center" style="padding:16px 8px;">
<table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;">
{''.join(casti)}
</table></td></tr></table>"""


def stranka(v: dict, email: bool, archiv_html: str = "") -> str:
    d = dt.date.fromisoformat(v["datum"])
    return f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dobré ráno, Česko – {e(datum_text(d))}</title>
<meta name="description" content="{e(v.get('predmet'))}">
<meta name="theme-color" content="{NOC}">
<meta property="og:title" content="Dobré ráno, Česko">
<meta property="og:description" content="Každé ráno v 6:30: co se stalo v noci a co vás dnes čeká.">
<meta property="og:image" content="{WEB}sdileni.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="Dobré ráno, Česko" href="{WEB}feed.xml">
</head><body style="margin:0;padding:0;background:#f3efe9;">
{telo(v, email)}
{archiv_html}
</body></html>"""


def main():
    v = json.loads((ROOT / "build/vydani.json").read_text(encoding="utf-8"))
    (ROOT / "build/email.html").write_text(stranka(v, email=True), encoding="utf-8")

    (DOCS / "vydani").mkdir(parents=True, exist_ok=True)
    (DOCS / "data").mkdir(parents=True, exist_ok=True)
    (DOCS / "data" / f"{v['datum']}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
    (DOCS / "vydani" / f"{v['datum']}.html").write_text(stranka(v, email=False), encoding="utf-8")

    archiv = sorted((DOCS / "data").glob("*.json"), reverse=True)
    vydani = [json.loads(p.read_text(encoding="utf-8")) for p in archiv[:30]]
    odkazy = "".join(
        f'<li><a href="vydani/{x["datum"]}.html" style="color:{TEXT};">{e(datum_text(dt.date.fromisoformat(x["datum"])))}</a>'
        f' – {e(x.get("predmet"))}</li>' for x in vydani)
    archiv_html = (f'<div style="max-width:600px;margin:0 auto 40px;padding:0 16px;font-family:{BEZPATKOVE};font-size:14px;color:{TEXT};">'
                   f'<h2 style="font-family:{PISMO};font-weight:normal;">Starší vydání</h2><ul>{odkazy}</ul></div>')
    (DOCS / "index.html").write_text(stranka(v, email=False, archiv_html=archiv_html), encoding="utf-8")

    polozky = "".join(
        f"<item><title>{e(x.get('predmet'))}</title><link>{WEB}vydani/{x['datum']}.html</link>"
        f"<guid>{WEB}vydani/{x['datum']}.html</guid><pubDate>{dt.datetime.fromisoformat(x['datum'] + 'T06:30:00+01:00').strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
        f"<description>{e(x.get('uvod'))}</description></item>" for x in vydani)
    (DOCS / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>Dobré ráno, Česko</title><link>{WEB}</link>"
        "<description>Ranní přehled: co se stalo v noci a co čeká Česko a svět dnes.</description>"
        f"<language>cs</language>{polozky}</channel></rss>", encoding="utf-8")
    print("Vyrenderováno:", v["datum"])


if __name__ == "__main__":
    main()
