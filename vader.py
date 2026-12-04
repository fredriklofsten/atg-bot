"""
Vädret vid banan från SMHI:s öppna data (gratis, ingen nyckel).

För varje lopp: lufttemperatur vid start, regn de senaste 24 timmarna och vindstyrka.
Mätstationen som ligger närmast banan används (högst 80 km bort).
Data sparas i data/vader/ så att samma timme aldrig hämtas två gånger.
"""
import json
import math
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

BAS = "https://opendata-download-metobs.smhi.se/api/version/1.0"
PARAM = {"temp": 1, "vind": 4, "regn": 7}   # momentan temp/tim, medelvind/tim, nederbörd summa/tim
SVERIGE = ZoneInfo("Europe/Stockholm")
MAX_KM = 80
FRAN = "2026-01-01"                            # äldre väder behövs inte

# Banornas läge (ungefärligt – vädret mäts ändå på närmaste station)
BANOR = {
    "Solvalla": (59.36, 17.93), "Åby": (57.63, 12.02), "Jägersro": (55.57, 13.06), "Axevalla": (58.39, 13.57),
    "Bergsåker": (62.43, 17.33), "Halmstad": (56.69, 12.86), "Romme": (60.46, 15.53), "Boden": (65.82, 21.69),
    "Eskilstuna": (59.39, 16.47), "Bollnäs": (61.34, 16.39), "Gävle": (60.67, 17.10), "Färjestad": (59.40, 13.45),
    "Örebro": (59.25, 15.24), "Hagmyren": (61.73, 17.10), "Kalmar": (56.67, 16.33), "Visby": (57.62, 18.30),
    "Rättvik": (60.89, 15.12), "Östersund": (63.18, 14.63), "Årjäng": (59.39, 12.13), "Skellefteå": (64.76, 20.97),
    "Mantorp": (58.35, 15.29), "Dannero": (62.95, 17.80), "Umåker": (63.84, 20.22), "Vaggeryd": (57.50, 14.15),
    "Lindesberg": (59.59, 15.23), "Solänget": (63.28, 18.69), "Åmål": (59.05, 12.70), "Tingsryd": (56.52, 14.98),
    "Hoting": (64.11, 16.18), "Arvika": (59.65, 12.59), "Oviken": (63.02, 14.38), "Lycksele": (64.60, 18.67),
    "Karlshamn": (56.17, 14.86), "Bro Park Trav": (59.52, 17.65), "Jönköping": (57.78, 14.16),
    "Göteborg Trav": (57.63, 12.02), "Henriksdal": (59.31, 18.11),
}


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def bana_lage(bana):
    if not isinstance(bana, str):
        return None
    if bana in BANOR:
        return BANOR[bana]
    for namn, lage in BANOR.items():      # t.ex. "ATG Riders League Åby"
        if namn in bana:
            return lage
    return None


class Vader:
    def __init__(self, data_dir="data", offline=False, arkiv=False):
        """arkiv=True hämtar också SMHI:s långa arkiv (bara för att fylla på gamla lopp)."""
        self.arkiv = arkiv
        self.mapp = Path(data_dir) / "vader"
        self.mapp.mkdir(parents=True, exist_ok=True)
        self.offline = offline
        self._stationer = {}
        self._serier = {}
        self.s = requests.Session()

    # ---------- stationer ----------
    def stationer(self, param):
        if param in self._stationer:
            return self._stationer[param]
        f = self.mapp / f"stationer_{param}.json"
        lista = None
        if f.exists() and (self.offline or time.time() - f.stat().st_mtime < 30 * 86400):
            lista = json.loads(f.read_text(encoding="utf-8"))
        elif not self.offline:
            try:
                d = self.s.get(f"{BAS}/parameter/{param}.json", timeout=30).json()
                lista = [[s["id"], s["latitude"], s["longitude"]] for s in d.get("station", []) if s.get("active")]
                f.write_text(json.dumps(lista), encoding="utf-8")
            except Exception as e:
                print(f"  (SMHI-stationer: {e})")
        self._stationer[param] = lista or []
        return self._stationer[param]

    def narmaste(self, lage, param):
        """Stationer inom MAX_KM, närmast först."""
        avst = sorted((_km(lage, (la, lo)), sid) for sid, la, lo in self.stationer(param))
        return [sid for d, sid in avst if d <= MAX_KM][:3]

    # ---------- mätserier ----------
    def _hamta_csv(self, param, sid):
        url = f"{BAS}/parameter/{param}/station/{sid}/period/corrected-archive/data.csv"
        r = self.s.get(url, timeout=120)
        if r.status_code != 200:
            return {}
        ut = {}
        for rad in r.text.splitlines():
            d = rad.split(";")
            if len(d) >= 3 and len(d[0]) == 10 and d[0] >= FRAN and d[0][:2] == "20":
                try:
                    ut[f"{d[0]}T{d[1][:2]}"] = float(d[2])
                except ValueError:
                    pass
        return ut

    def _hamta_json(self, param, sid, period):
        r = self.s.get(f"{BAS}/parameter/{param}/station/{sid}/period/{period}/data.json", timeout=60)
        if r.status_code != 200:
            return {}
        ut = {}
        for v in r.json().get("value") or []:
            try:
                t = datetime.fromtimestamp(v["date"] / 1000, tz=timezone.utc)
                ut[t.strftime("%Y-%m-%dT%H")] = float(v["value"])
            except (KeyError, ValueError, TypeError):
                pass
        return ut

    def serie(self, param, sid, behov_till=None):
        """{'ÅÅÅÅ-MM-DDTHH' (UTC): värde}. Hämtar mer om serien inte räcker fram till behov_till."""
        nyckel = (param, sid)
        f = self.mapp / f"{param}_{sid}.json"
        if nyckel not in self._serier:
            self._serier[nyckel] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        s = self._serier[nyckel]
        if self.offline:
            return s
        andrad = False
        if not s:
            if self.arkiv:
                s.update(self._hamta_csv(param, sid))
            s.update(self._hamta_json(param, sid, "latest-months"))
            andrad = True
        if behov_till and (not s or max(s) < behov_till):
            senast = max(s) if s else ""
            nu = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
            if senast < (datetime.now(timezone.utc) - timedelta(hours=20)).strftime("%Y-%m-%dT%H"):
                s.update(self._hamta_json(param, sid, "latest-months"))
            if senast < nu:
                s.update(self._hamta_json(param, sid, "latest-day"))
            andrad = True
        if andrad:
            f.write_text(json.dumps(s, separators=(",", ":")), encoding="utf-8")
        return s

    # ---------- vädret för ett lopp ----------
    def for_lopp(self, bana, starttid):
        """{'temp': °C vid start, 'regn24': mm senaste 24 h, 'vind': m/s} – None där data saknas."""
        ut = {"temp": None, "regn24": None, "vind": None}
        lage = bana_lage(bana)
        if not lage or not starttid:
            return ut
        try:
            t = datetime.fromisoformat(str(starttid)[:19])
        except ValueError:
            return ut
        t = (t.replace(tzinfo=SVERIGE) if t.tzinfo is None else t).astimezone(timezone.utc)
        # Loppet har inte startat: använd senaste mätningen (SMHI ligger ungefär en timme efter)
        t = min(t, datetime.now(timezone.utc) - timedelta(minutes=70))
        tim = t.strftime("%Y-%m-%dT%H")
        for namn in ("temp", "vind"):
            for sid in self.narmaste(lage, PARAM[namn]):
                s = self.serie(PARAM[namn], sid, tim)
                for d in (0, -1, 1, -2, -3):
                    k = (t + timedelta(hours=d)).strftime("%Y-%m-%dT%H")
                    if k in s:
                        ut[namn] = s[k]
                        break
                if ut[namn] is not None:
                    break
        for sid in self.narmaste(lage, PARAM["regn"]):
            s = self.serie(PARAM["regn"], sid, tim)
            timmar = [(t - timedelta(hours=h)).strftime("%Y-%m-%dT%H") for h in range(24)]
            varden = [s[k] for k in timmar if k in s]
            if len(varden) >= 18:
                ut["regn24"] = round(sum(varden) * 24 / len(varden), 1)
                break
        return ut


# ---------- egenskaper för modellen ----------
# Vädret är detsamma för alla hästar i ett lopp och påverkar därför inte vem som vinner i sig.
# Det som kan spela roll är hur vädret slår mot OLIKA hästar: barfota i kyla, galopprisk i regn,
# innerspår på tung bana, snabba hästar på slow bana. Därför används kombinationer.
VADER_FEATURES = ["kyla_barfota", "regn_galopp", "regn_inner", "vind_inner", "kyla_fart", "regn_fart"]


def lagg_till_egenskaper(df):
    """Lägg till väderkombinationerna (kräver kolumnerna temp, regn24, vind)."""
    import numpy as np
    import pandas as pd
    num = lambda c: pd.to_numeric(df[c], errors="coerce") if c in df else pd.Series(np.nan, index=df.index)
    temp, regn, vind = num("temp"), num("regn24"), num("vind")
    kyla = (-temp).clip(lower=0) / 5            # 0 vid plusgrader, 1 per 5 minusgrader
    blott = (regn.clip(upper=20) / 5)            # 1 per 5 mm
    barfota = ((num("barfota_fram").fillna(0) + num("barfota_bak").fillna(0)) > 0).astype(float)
    fart = -num("km5_rel")                       # större = snabbare än fältet
    nya = {"kyla_barfota": kyla * barfota, "regn_galopp": blott * num("galopp_andel5"),
           "regn_inner": blott * num("spar_inner"), "vind_inner": (vind / 5) * num("spar_inner"),
           "kyla_fart": kyla * fart, "regn_fart": blott * fart}
    for k, v in nya.items():
        if k not in df or df[k].isna().all():   # avstängd av AI-forskaren (nollor) rörs inte
            df[k] = v
    return df
