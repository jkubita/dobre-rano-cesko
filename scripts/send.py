"""Odeslání vydání přes Brevo (bezplatný tarif, 300 e-mailů denně).

Režim test  -> seznam BREVO_TEST_LIST_ID (výchozí 2 = „Your first list“, jen editor)
Režim ostry -> seznam BREVO_LIST_ID (výchozí 3 = „Dobré ráno, Česko – odběratelé“)
Odeslání je naplánované na 6:30 pražského času; je-li už pozdě, odejde hned.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parent.parent
PRAHA = ZoneInfo("Europe/Prague")
API = "https://api.brevo.com/v3"
ODESILATEL = {"name": "Dobré ráno, Česko", "email": "rano@novinarna.cz"}


def main():
    rezim = os.environ.get("REZIM", "test")
    test_list = int(os.environ.get("BREVO_TEST_LIST_ID", "2"))
    # V ostrém režimu jde vydání odběratelům i editorovi (testovací seznam); Brevo duplicity sloučí.
    list_ids = [int(os.environ.get("BREVO_LIST_ID", "3")), test_list] if rezim == "ostry" else [test_list]
    list_id = ",".join(map(str, list_ids))
    v = json.loads((ROOT / "build/vydani.json").read_text(encoding="utf-8"))
    html = (ROOT / "build/email.html").read_text(encoding="utf-8")
    hlavicky = {"api-key": os.environ["BREVO_API_KEY"], "accept": "application/json",
                "content-type": "application/json"}

    ted = dt.datetime.now(PRAHA)
    odeslat_v = dt.datetime.combine(ted.date(), dt.time(6, 30), PRAHA)
    predmet = v.get("predmet") or "Dobré ráno, Česko"
    if rezim == "test":
        predmet = "[TEST] " + predmet

    kampan = {
        "name": f"Dobré ráno, Česko {v['datum']} ({rezim})",
        "subject": predmet,
        "sender": ODESILATEL,
        "htmlContent": html,
        "recipients": {"listIds": list_ids},
        "inlineImageActivation": False,
    }
    naplanovat = ted < odeslat_v - dt.timedelta(minutes=3)
    if naplanovat:
        kampan["scheduledAt"] = odeslat_v.isoformat()

    r = requests.post(f"{API}/emailCampaigns", headers=hlavicky, json=kampan, timeout=60)
    if r.status_code >= 300:
        print("CHYBA vytvoření kampaně:", r.status_code, r.text)
        sys.exit(1)
    cid = r.json()["id"]

    if not naplanovat:
        r = requests.post(f"{API}/emailCampaigns/{cid}/sendNow", headers=hlavicky, timeout=60)
        if r.status_code >= 300:
            print("CHYBA odeslání:", r.status_code, r.text)
            sys.exit(1)
        print(f"Kampaň {cid} odeslána hned na seznam {list_id}.")
    else:
        print(f"Kampaň {cid} naplánována na {odeslat_v:%H:%M} na seznam {list_id}.")


if __name__ == "__main__":
    main()
