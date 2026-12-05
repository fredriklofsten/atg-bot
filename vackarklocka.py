"""Väckarklockan: körs sist i varje pass och bestämmer när nästa pass ska starta.

GitHubs eget schema (cron) är opålitligt – ibland startar det timmar för sent, ibland inte alls.
Därför väcker boten sig själv: när ett pass är klart sover väckarklockan tills det är
30 minuter kvar till nästa svenska travlopp (1 timme om dagens omträning inte är gjord, på
måndagar 2,5 timmar så att AI-forskaren också hinner)
och startar sedan nästa pass. Är det mer än 5 timmar dit sover den 5 timmar och lämnar över
till en ny väckarklocka (ett GitHub-jobb får köra högst 6 timmar).

Skriver 'vanta=true' eller 'vanta=false' till $GITHUB_OUTPUT: true = nästa körning ska bara
fortsätta sova, false = nästa körning ska vakta loppen.
Bara standardbiblioteket, så att jobbet startar på några sekunder.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import config

TZ = ZoneInfo("Europe/Stockholm")
URL = "https://www.atg.se/services/racinginfo/v1/api/calendar/day/{}"
HEADERS = {"User-Agent": "Mozilla/5.0 (privat ATG-bot for egen analys)", "Accept": "application/json"}
MAX_SOVA_MIN = 300          # 5 h, under GitHubs gräns på 6 h per jobb
FORE_MIN = 30               # starta passet 30 min före första loppet
FORE_MIN_TRANA = 60         # dagens omträning (hämta gårdagens lopp + lär om) är inte gjord än
FORE_MIN_MANDAG = 150       # måndag: AI-forskaren och arenan tränas också
EFTER_KRASCH_MIN = 20       # kraschade passet? vänta lite så att det inte blir en kraschloop


def starttider(dag):
    """Starttider för alla svenska travlopp en dag som inte är avgjorda (tom lista om ATG inte svarar)."""
    for forsok in range(3):
        try:
            req = urllib.request.Request(URL.format(dag), headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                kal = json.load(r)
            break
        except Exception as e:
            print(f"ATG svarade inte ({e}), försöker igen")
            time.sleep(20)
    else:
        return None
    ut = []
    for t in kal.get("tracks", []):
        if t.get("countryCode") not in config.LANDER or t.get("sport") != config.SPORT:
            continue
        for r in t.get("races", []):
            if r.get("status") != "results" and r.get("startTime"):
                st = datetime.fromisoformat(r["startTime"])
                ut.append(st if st.tzinfo else st.replace(tzinfo=TZ))
    return ut


def nasta_lopp(nu):
    """Första loppet som inte startat än (idag eller de närmaste dagarna)."""
    for d in range(4):
        tider = starttider((nu + timedelta(days=d)).date().isoformat())
        if tider is None:
            return None
        kommande = [t for t in tider if t > nu - timedelta(minutes=3)]
        if kommande:
            return min(kommande)
    return None


def main():
    nu = datetime.now(TZ)
    nasta = nasta_lopp(nu)
    if nasta is None:
        print("Hittade inget kommande lopp (eller ATG svarar inte) – sover 5 h och kollar igen.")
        vakna, vanta = nu + timedelta(minutes=MAX_SOVA_MIN), True
    else:
        def gjort(fil):
            f = Path(fil)
            return f.exists() and f.read_text().strip() == nasta.date().isoformat()
        fore = FORE_MIN
        if not gjort("data/senaste_trana.txt"):
            fore = FORE_MIN_TRANA
        if nasta.weekday() == 0 and not gjort("data/senaste_mandag.txt"):
            fore = FORE_MIN_MANDAG
        vakna = nasta - timedelta(minutes=fore)
        vanta = False
        if vakna - nu > timedelta(minutes=MAX_SOVA_MIN):
            vakna, vanta = nu + timedelta(minutes=MAX_SOVA_MIN), True
        print(f"Nästa lopp: {nasta:%a %d/%m %H:%M}. Nästa pass startar {vakna:%a %d/%m %H:%M}"
              + (" (bara för att sova vidare)." if vanta else "."))
    if os.environ.get("KOR_RESULTAT") == "failure":
        vakna = max(vakna, nu + timedelta(minutes=EFTER_KRASCH_MIN))
        print(f"Passet kraschade – väntar minst {EFTER_KRASCH_MIN} min innan nästa försök.")
    sov = max(0.0, (vakna - nu).total_seconds())
    print(f"Sover {sov / 60:.0f} min.")
    sys.stdout.flush()
    time.sleep(sov)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"vanta={'true' if vanta else 'false'}\n")


if __name__ == "__main__":
    main()
