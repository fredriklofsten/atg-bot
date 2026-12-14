"""
Analysmotorn: tar ett V-spel eller ett lopp och räknar fram botens förslag.
Används både av 'tips' (du kör själv) och 'automat' (GitHub kör var 10:e minut).
"""
import os
from datetime import datetime

import numpy as np
import pandas as pd

import json
import math

import requests

import config
import strategy
from features import rader_fran_spel
from model import marknads_p

SYSTEMNAMN = (("Försiktig", 0.3), ("Balanserad", 1.0), ("Skrällvänlig", 2.0))


_START = datetime.now()


def _fart():
    return float(os.environ.get("ATG_FART", "1"))


def nu():
    """Aktuell svensk tid. För test: ATG_NU='2026-11-16T18:10' (startklocka) och ATG_FART=30 (snabbspolning)."""
    if os.environ.get("ATG_NU"):
        return datetime.fromisoformat(os.environ["ATG_NU"]) + (datetime.now() - _START) * _fart()
    return datetime.now()


def sov(sekunder):
    """Vänta (i testläge snabbspolas väntan)."""
    import time
    time.sleep(max(sekunder, 0) / _fart())


def minuter_kvar(starttid):
    """Minuter tills start (negativt = har startat). starttid = '2026-11-16T18:20:00' (svensk tid)."""
    try:
        return (datetime.fromisoformat(str(starttid)[:19]) - nu()).total_seconds() / 60
    except ValueError:
        return None


def df_for_spel(spel, typ, klient=None, rorelse=None, ai=None):
    df = pd.DataFrame(rader_fran_spel(spel, typ, klient, rorelse, ai))
    if df.empty:
        return df
    # Avdelningarnas ordning enligt ATG. Sortera INTE på loppnummer: V-spel över två banor kan ha
    # två lopp med samma nummer (t.ex. Solvalla 9 och Bergsåker 9), och då blandades hästarna ihop.
    ordning = {r.get("id"): i for i, r in enumerate((spel or {}).get("races", []))}
    df["avd"] = df["lopp_id"].map(ordning).fillna(df["lopp_nr"]).astype(int)
    return df.sort_values(["avd", "nr"]).reset_index(drop=True)


def analysera_system(klient, modell, g, budget, rorelse=None, ai=None):
    """V-spel -> dict med avdelningar och tre system. None om data saknas."""
    spel = klient.spel(g["id"], farsk=True)
    df = df_for_spel(spel, g["typ"], klient, rorelse, ai)
    if df.empty:
        return None
    odds_oppna = bool(pd.to_numeric(df["odds"], errors="coerce").notna().mean() > 0.5
                      and df["omsattning"].median() >= config.MIN_OMSATTNING)
    if not odds_oppna:
        df["odds"] = np.nan            # tidiga odds är brus – använd streck + egen analys
    df["p"] = modell.p_slutlig(df)
    avdrag = 1 - g["returnToPlayer"] / 100 if g.get("returnToPlayer") else config.AVDRAG.get(g["typ"], 0.35)
    radpris = config.RADPRIS.get(g["typ"], 1.0)
    avd, visning = [], []
    for i, (_, l) in enumerate(df.groupby("avd", sort=True), 1):
        l = l.sort_values("p", ascending=False)
        s = pd.to_numeric(l["streck"], errors="coerce").fillna(l["p"] * 100).values / 100
        s = np.maximum(s, 0.01)                       # tidiga streck kan vara 0 %
        s = 0.85 * s / s.sum() + 0.15 / len(s)        # jämna ut brus i tidiga streck
        avd.append((list(l["nr"]), list(l["p"]), list(s)))
        visning.append({"avd": i, "lopp_nr": int(l["lopp_nr"].iloc[0]), "spik": bool(l["p"].iloc[0] >= 0.45),
                        "hastar": [{"nr": int(n), "hast": h, "p": float(p), "streck": float(st)}
                                   for n, h, p, st in zip(l["nr"], l["hast"], l["p"], s)]})
    system = {}
    for namn, vikt in SYSTEMNAMN:
        sy = strategy.bygg_system(avd, budget, radpris, avdrag, vardevikt=vikt)
        sy["val"] = "/".join(",".join(str(n) for n in v) for v in sy["avdelningar"])
        sy["avdelningar"] = [[int(n) for n in v] for v in sy["avdelningar"]]
        system[namn] = {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in sy.items()}
    if getattr(config, "VARDELAGE", False):
        system["Värde"] = varde_system(avd, visning, min(budget, config.VARDE_BUDGET), radpris, avdrag)
    # Jackpott: pengar från tidigare omgångar läggs ovanpå potten -> lägre krav på värdeindex
    jackpott = float(g.get("jackpotAmount") or (spel.get("pools", {}).get(g["typ"], {}) or {}).get("jackpotAmount") or 0)
    oms = float(((spel.get("pools", {}) or {}).get(g["typ"], {}) or {}).get("turnover") or 0) / 100
    netto = oms * (1 - avdrag)
    jp_faktor = min(1 + jackpott / netto, 3.0) if (jackpott and netto > 100000) else 1.0
    return {"id": g["id"], "typ": g["typ"], "bana": g["bana"], "start": g.get("startTime"),
            "avdrag": avdrag, "kravs": 1 / (1 - avdrag) / jp_faktor, "odds_oppna": odds_oppna,
            "jackpott": jackpott, "omsattning": oms, "jp_faktor": jp_faktor,
            "avdelningar": visning, "system": system}


def varde_system(avd, visning, budget, radpris, avdrag):
    """Värdeläget: billigt system som jagar spikar som få andra spelat.
    Hästar läggs bara till om botens chans är minst lika stor som streckprocenten,
    och skillnaden räknas aldrig som större än VARDE_MAX_KVOT (större = oftast botens misstag)."""
    sy = strategy.bygg_system(avd, budget, radpris, avdrag, vardevikt=config.VARDE_VIKT,
                              min_kvot=config.VARDE_MIN_KVOT, max_kvot=config.VARDE_MAX_KVOT, varde_start=True)
    spikar = []
    for (nr, p, s), v, vis in zip(avd, sy["avdelningar"], visning):
        if len(v) != 1:
            continue
        i = nr.index(v[0])
        kvot = p[i] / max(s[i], 0.01)
        if kvot >= config.VARDESPIK_KVOT and p[i] >= config.VARDESPIK_MIN_P:
            spikar.append({"avd": vis["avd"], "nr": int(v[0]), "hast": vis["hastar"][i]["hast"],
                           "p": float(p[i]), "streck": float(s[i]), "kvot": float(kvot)})
    sy["val"] = "/".join(",".join(str(n) for n in v) for v in sy["avdelningar"])
    sy["avdelningar"] = [[int(n) for n in v] for v in sy["avdelningar"]]
    sy["vardespikar"] = spikar
    return {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in sy.items()}


def analysera_lopp(klient, modell, l, bank, rorelse=None, ai=None, spel=None, data_dir="data", min_omsattning=None):
    """Ett lopp -> dict med favoriter och värdespel (Vinnare, Plats, Trio, Tvilling + korspool)."""
    spel = spel or klient.spel(f"vinnare_{l['lopp_id']}", farsk=True)
    df = df_for_spel(spel, "vinnare", klient, rorelse, ai)
    if df.empty or pd.to_numeric(df["odds"], errors="coerce").isna().all():
        return None
    ut = {"lopp_id": l["lopp_id"], "bana": l["bana"], "nr": l["nr"], "start": l["starttid"],
          "omsattning": float(df["omsattning"].max() or 0), "for_lite_pengar": False, "favoriter": [], "spel": []}
    if ut["omsattning"] < (config.MIN_OMSATTNING if min_omsattning is None else min_omsattning):
        ut["for_lite_pengar"] = True
        return ut
    p = modell.p_slutlig(df)
    lopp = df.to_dict("records")
    ordning = np.argsort(-p)
    ut["favoriter"] = [{"nr": int(lopp[i]["nr"]), "hast": lopp[i]["hast"], "p": float(p[i]),
                        "odds": float(lopp[i]["odds"]) if lopp[i]["odds"] else None,
                        "rorelse": float(lopp[i]["rorelse"]) if not lopp[i]["rorelse_saknas"] else None,
                        "ai": float(lopp[i]["ai_poang"]) if not lopp[i]["ai_saknas"] else None}
                       for i in ordning[:4]]
    # Störst marknadsrörelser (spelas ner = smarta pengar?)
    ut["rorelser"] = sorted([{"nr": int(r["nr"]), "hast": r["hast"], "rorelse": float(r["rorelse"])}
                             for r in lopp if not r["rorelse_saknas"] and abs(r["rorelse"]) >= 0.15],
                            key=lambda x: -x["rorelse"])[:3]
    pm = marknads_p(df).values
    for f in strategy.vinnare_plats(lopp, p, bank, getattr(modell, "plats_vikt", None)):
        if f["insats"] > 0:
            ut["spel"].append({"typ": f["typ"], "val": str(f["nr"]), "hast": f["hast"], "chans": float(f["chans"]),
                               "odds": float(f["odds"]), "overvarde": float(f["overvarde"]), "insats": f["insats"],
                               "spel_id": f"vinnare_{l['lopp_id']}"})
    for typ in ("trio", "tvilling"):
        ts = klient.spel(f"{typ}_{l['lopp_id']}", farsk=True)
        pool = (ts or {}).get("pools", {}).get(typ)
        for v in strategy.kombinationer(lopp, p, pool, typ)["varde"][:config.MAX_KOMBO_PER_LOPP]:
            ut["spel"].append({"typ": typ.capitalize(), "val": "-".join(map(str, v["kombo"])), "hast": "",
                               "chans": float(v["chans"]), "odds": float(v["odds"]),
                               "overvarde": float(v["overvarde"]), "insats": 10, "spel_id": f"{typ}_{l['lopp_id']}"})
        # Korspool: bara marknadens egna vinnarodds jämförda med den här potten (ingen egen spådom)
        for v in strategy.kombinationer(lopp, pm, pool, typ)["varde"][:config.MAX_KOMBO_PER_LOPP]:
            if v["overvarde"] >= config.KORSPOOL_OVERVARDE:
                ut["spel"].append({"typ": typ.capitalize() + "-pool", "val": "-".join(map(str, v["kombo"])),
                                   "hast": "", "chans": float(v["chans"]), "odds": float(v["odds"]),
                                   "overvarde": float(v["overvarde"]), "insats": 10,
                                   "spel_id": f"{typ}_{l['lopp_id']}"})
    for f in strategy.vinnare_plats(lopp, pm, bank, getattr(modell, "plats_vikt", None)):
        if f["typ"] == "Plats" and f["insats"] > 0 and f["overvarde"] >= config.KORSPOOL_OVERVARDE:
            ut["spel"].append({"typ": "Plats-pool", "val": str(f["nr"]), "hast": f["hast"], "chans": float(f["chans"]),
                               "odds": float(f["odds"]), "overvarde": float(f["overvarde"]),
                               "insats": f["insats"], "spel_id": f"vinnare_{l['lopp_id']}"})
    # Ta bort korspool-spel som redan finns som vanligt spel på samma val
    vanliga = {(s["typ"], s["val"]) for s in ut["spel"] if "-pool" not in s["typ"]}
    ut["spel"] = [s for s in ut["spel"] if "-pool" not in s["typ"] or (s["typ"][:-5], s["val"]) not in vanliga]
    # Lärdomar från förlorade spel: sänk chansen i speltyper där boten visat sig överskatta sig
    import analys
    ut["spel"] = analys.justera_spel(ut["spel"], analys.forsiktighet(data_dir), bank, analys.kalibrering_k(data_dir))
    return ut


def spara_lopp_spel(kassa, analys, bank, lagda=None):
    """Lägg loppets värdespel i papperskassan. Returnerar ny bankrulle (lagda spel läggs i listan lagda)."""
    for s in analys["spel"]:
        if 0 < s["insats"] <= bank and kassa.lagg(s["spel_id"], analys["lopp_id"], s["typ"], s["val"],
                                                  s["insats"], s["odds"], s["chans"], kommentar=s.get("hast", "")):
            bank -= s["insats"]
            if lagda is not None:
                lagda.append(s)
    return bank


def rorelse_fran_logg(logg_lopp, lopp_id):
    """Oddslogg {nr: [[min_kvar, odds], ...]} -> {(lopp_id, nr): log(tidigt odds / senaste odds)}.
    Positivt = hästen har spelats ner (pengar strömmar in)."""
    ut = {}
    for nr, punkter in (logg_lopp or {}).items():
        punkter = [p for p in punkter if p[1] and p[1] > 1]
        if len(punkter) < 2:
            continue
        tidiga = [p for p in punkter if p[0] >= 12] or [punkter[0]]
        tidig, sen = tidiga[-1], punkter[-1]
        if tidig[0] - sen[0] < 6:          # för kort tid mellan mätningarna för att säga något
            continue
        ut[(lopp_id, int(nr))] = math.log(tidig[1] / sen[1])
    return ut


def spara_system(kassa, analys, bank):
    """Spara det balanserade systemet (och värdesystemet) om villkoren är uppfyllda."""
    if config.SYSTEM_BARA_JACKPOTT and not analys.get("jackpott"):
        return bank
    for namn, etikett in (("Balanserad", ""), ("Värde", "värdeläge · ")):
        sy = analys["system"].get(namn)
        if not sy or sy["kostnad"] <= 0:
            continue
        if (analys["odds_oppna"] and sy["vardeindex"] >= analys["kravs"]
                and sy["kostnad"] <= bank * config.MAX_SYSTEM_ANDEL):
            if kassa.lagg(analys["id"], "", analys["typ"], sy["val"], sy["kostnad"], chans=sy["traffchans"],
                          kommentar=f"{etikett}värdeindex {sy['vardeindex']:.2f}"):
                bank -= sy["kostnad"]
    return bank


# ---------------- AI-betyg av ATG:s spelkommentarer ----------------
def ai_betyg(klient, lopp_id, hastar):
    """Låter Claude läsa ATG:s kommentar för varje häst och ge -2..+2. Kräver ANTHROPIC_API_KEY.
    hastar: [(nr, namn)]. Returnerar {nr: poäng} eller {} om det inte gick."""
    nyckel = os.environ.get("ANTHROPIC_API_KEY")
    kom = klient.kommentarer(lopp_id) or {}
    if not nyckel or not kom:
        return {}
    rader = "\n".join(f"{nr} {namn}: {kom.get(str(nr), '(ingen kommentar)')}" for nr, namn in hastar)
    fraga = ("Du betygsätter travhästar inför ett lopp utifrån ATG:s korta spelkommentarer. "
             "Ge varje startnummer ett heltal från -2 (kommentaren talar tydligt emot hästen) till +2 "
             "(talar tydligt för). 0 om kommentaren är neutral eller saknas. Svara ENBART med JSON, "
             'till exempel {"1": 0, "2": 1}.\n\n' + rader)
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=40, headers={
            "x-api-key": nyckel, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": config.AI_MODELL, "max_tokens": 1000, "messages": [{"role": "user", "content": fraga}]})
        if r.status_code != 200:
            print(f"  (AI-betyg: svar {r.status_code}: {r.text[:200]})")
            return {}
        # Svaret kan innehålla flera block (t.ex. tänkande först) – läs bara textblocken
        text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        if not text:
            print(f"  (AI-betyg: ingen text i svaret, block: {[b.get('type') for b in r.json().get('content', [])]})")
        return tolka_ai_svar(text)
    except Exception as e:
        print(f"  (AI-betyg misslyckades: {e})")
        return {}


def tolka_ai_svar(text):
    start, slut = text.find("{"), text.rfind("}")
    if start < 0 or slut < 0:
        return {}
    try:
        d = json.loads(text[start:slut + 1])
    except ValueError:
        return {}
    ut = {}
    for k, v in d.items():
        try:
            ut[int(k)] = max(-2, min(2, int(v)))
        except (ValueError, TypeError):
            continue
    return ut


# ---------------- Notis till mobilen (ntfy.sh) ----------------
def notis(titel, text, prio="default", knappar=None, klick=None, taggar=("horse",)):
    """Skickar en notis till appen ntfy om NTFY_AMNE är satt (gratis, ingen inloggning).
    knappar: ntfy-actions, t.ex. [{"action": "view", "label": "Öppna", "url": "..."}] (max 3).
    klick: adress som öppnas när man trycker på själva notisen."""
    import config
    if not getattr(config, "NOTISER_PA", True):
        return False
    amne = os.environ.get("NTFY_AMNE")
    if not amne:
        return False
    prio_nr = {"min": 1, "low": 2, "default": 3, "high": 4, "urgent": 5, "max": 5}.get(str(prio), prio)
    data = {"topic": amne, "title": titel, "message": text, "priority": prio_nr, "tags": list(taggar)}
    if knappar:
        data["actions"] = knappar[:3]
    if klick:
        data["click"] = klick
    try:
        requests.post("https://ntfy.sh/", json=data, timeout=10)
        return True
    except requests.RequestException as e:
        print(f"  (notis misslyckades: {e})")
        return False


# ---------------- Program och veckans V-spel (för appen) ----------------
def _num(x):
    try:
        x = float(x)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def program_lopp(klient, modell, l, spel=None, rorelse=None, ai=None):
    """Hela startlistan för ett lopp, som i programmet hos ett ombud, plus botens chans och tankar."""
    spel = spel or klient.spel(f"vinnare_{l['lopp_id']}", farsk=l.get("status") != "results")
    df = df_for_spel(spel, "vinnare", klient, rorelse, ai)
    if df.empty:
        return None
    p = modell.p_slutlig(df)
    pm = marknads_p(df).values
    skal = modell.forklara(df)
    rad0 = df.iloc[0]
    hastar = []
    for i, r in df.iterrows():
        odds = _num(r["odds"])
        hastar.append({
            "nr": int(r["nr"]), "hast": r["hast"], "kon": r.get("kon", ""), "alder": int(r["alder"]),
            "kusk": r["kusk"], "tranare": r.get("tranare", ""), "spar": int(r.get("spar") or r["nr"]),
            "avstand": int(r.get("avstand") or r["distans"]), "rekord": r.get("rekord_txt", ""),
            "form": r.get("form_txt", ""), "vila": _num(r.get("dagar_vila")), "skor": r.get("skor_txt", ""),
            "intjanat": _num(r.get("intjanat")), "starter": int(r.get("liv_starter") or 0),
            "seg": f"{int(r.get('liv_1') or 0)}-{int(r.get('liv_2') or 0)}-{int(r.get('liv_3') or 0)}",
            "odds": odds, "p": float(p[i]), "pm": float(pm[i]),
            "varde": (float(p[i]) * odds - 1) if odds else None,
            "rorelse": None if r["rorelse_saknas"] else float(r["rorelse"]),
            "ai": None if r["ai_saknas"] else float(r["ai_poang"]),
            "skal": skal[i], "placering": _num(r.get("placering")),
        })
    fav = max(hastar, key=lambda h: h["p"])
    mfav = max(hastar, key=lambda h: h["pm"])
    varde = sorted([h for h in hastar if h["varde"] is not None and h["varde"] >= config.MIN_OVERVARDE
                    and h["p"] >= config.MIN_SANNOLIKHET], key=lambda h: -h["varde"])
    return {"lopp_id": l["lopp_id"], "bana": l["bana"], "nr": l["nr"], "start": l["starttid"],
            "status": l.get("status"), "namn": rad0.get("loppnamn", ""), "distans": int(rad0["distans"]),
            "startmetod": "autostart" if rad0["auto"] else "voltstart", "antal": len(hastar),
            "vader": {k: _num(rad0.get(k)) for k in ("temp", "regn24", "vind")},
            "omsattning": float(df["omsattning"].max() or 0), "hastar": hastar,
            "favorit": fav["nr"], "marknadsfavorit": mfav["nr"], "varde": [h["nr"] for h in varde[:3]]}


def veckans_vspel(klient, modell, bank, dagar=7):
    """V-spel kommande dagar (svenska travbanor) med avdelningar, chanser, streck och förslag."""
    from datetime import timedelta
    from atg_api import spel_i_kalender
    ut = []
    for d in range(dagar):
        dag = (nu().date() + timedelta(days=d)).isoformat()
        kal = klient.kalender(dag)
        for g in spel_i_kalender(kal, config.SYSTEMSPEL):
            if g["land"] not in config.LANDER or g["sport"] != config.SPORT or g.get("status") == "results":
                continue
            if g["typ"] not in ("V85", "V86", "V64", "V65", "GS75", "V75"):   # bara de stora omgångarna i veckovyn
                continue
            try:
                an = analysera_system(klient, modell, g, min(config.SYSTEM_BUDGET, bank * config.MAX_SYSTEM_ANDEL))
            except Exception as e:              # en trasig omgång ska inte stoppa resten
                print(f"  (kunde inte analysera {g.get('id')}: {e})")
                continue
            if not an:
                continue
            spel = klient.spel(g["id"])
            df = df_for_spel(spel, g["typ"], klient)
            if not df.empty:
                df["p"] = modell.p_slutlig(df)
                skal = modell.forklara(df)
                avd_nr = {v: i for i, v in enumerate(sorted(df["avd"].unique()), 1)}
                extra = {(avd_nr[r.avd], r.nr): (r, s) for r, s in zip(df.itertuples(), skal)}
                for a in an["avdelningar"]:
                    for h in a["hastar"]:
                        r, s = extra.get((a["avd"], h["nr"]), (None, []))
                        if r is not None:
                            h.update({"kusk": r.kusk, "form": getattr(r, "form_txt", ""), "skal": s,
                                      "tranare": getattr(r, "tranare", ""), "spar": int(getattr(r, "spar", 0) or 0)})
            an["dag"] = dag
            ut.append(an)
    return sorted(ut, key=lambda a: str(a["start"]))
