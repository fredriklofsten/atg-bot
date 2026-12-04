"""
Hästregistret: allt boten vet om varje häst, samlat per häst och sparat mellan körningarna.

Källor (allt från ATG):
  - data/dataset.csv          alla lopp boten samlat (spår, kusk, odds, placering ...)
  - data/raw/hastar/<id>.json hästens hela resultatlista (km-tid, galopp, lopp utomlands ...)
  - data/raw/spel/*.json      startlistor (stamtavla, tränare, ägare, uppfödare, hemmabana, nästa start)
  - data/prognoser.csv        botens och marknadens chans före varje lopp

Resultatet skrivs till docs/hastar/ så att appen kan visa det:
  - index.json   en rad per häst för sökningen
  - <nr>.json    hästarna uppdelade i 32 filer (hast_id % 32), så att mobilen bara laddar en liten fil

Registret växer för varje körning: inget försvinner när rådatan (som inte sparas på GitHub) är borta.
"""
import json
import math
from datetime import date
from pathlib import Path

import pandas as pd

ANTAL_FILER = 32
MAX_STARTER = 40          # så många starter sparas per häst (de senaste)
UT_MAPP = "docs/hastar"

# Kolumner i en start: [datum, bana, lopp_id, distans, metod, spår, kusk, placering, galopp, km, odds, p_bot, p_odds, nr]
D, BANA, LOPP, DIST, METOD, SPAR, KUSK, PLAC, GALOPP, KM, ODDS, PBOT, PODDS, NR = range(14)
TOM_START = [None] * 14


def _num(x):
    try:
        x = float(x)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def _int(x):
    x = _num(x)
    return None if x is None else int(x)


def _km(t):
    """{'minutes': 1, 'seconds': 14, 'tenths': 5} -> 74.5 (sekunder per km)."""
    if not isinstance(t, dict):
        return None
    s = (t.get("minutes") or 0) * 60 + (t.get("seconds") or 0) + (t.get("tenths") or 0) / 10
    return round(s, 1) if 55 < s < 110 else None


def _namn(p):
    if not isinstance(p, dict):
        return None
    return p.get("name") or (f"{p.get('firstName', '')} {p.get('lastName', '')}".strip() or None)


def _las_json(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except Exception:
        return None


def _fil(ut, hid):
    return Path(ut) / f"{int(hid) % ANTAL_FILER}.json"


def _ny_hast():
    return {"n": None, "s": []}


def _satt_start(h, lopp_id, varden):
    """Lägg in eller fyll på en start (nyckel = lopp_id). Bara tomma fält fylls, utom placering/km som skrivs över."""
    for s in h["s"]:
        if s[LOPP] == lopp_id:
            for i, v in varden.items():
                if v is not None and (s[i] is None or i in (PLAC, KM, GALOPP, ODDS)):
                    s[i] = v
            return
    s = list(TOM_START)
    s[LOPP] = lopp_id
    for i, v in varden.items():
        s[i] = v
    h["s"].append(s)


# ---------------- källorna ----------------
def _fran_dataset(reg, data_dir):
    f = Path(data_dir) / "dataset.csv"
    if not f.exists():
        return
    kol = ["lopp_id", "datum", "bana", "nr", "hast", "hast_id", "kusk", "distans", "avstand", "startmetod", "spar",
           "odds", "slutodds", "placering", "alder", "kon", "tranare", "rekord_txt", "liv_starter", "liv_1",
           "liv_2", "liv_3", "intjanat"]
    df = pd.read_csv(f, usecols=lambda c: c in kol, low_memory=False)
    df = df[df.hast_id.notna()].sort_values("datum")
    for r in df.itertuples(index=False):
        hid = int(r.hast_id)
        h = reg.setdefault(hid, _ny_hast())
        h["n"] = r.hast if isinstance(r.hast, str) else h["n"]
        for k, v in (("a", _int(r.alder)), ("k", r.kon if isinstance(r.kon, str) else None),
                     ("tr", r.tranare if isinstance(r.tranare, str) else None),
                     ("rek", r.rekord_txt if isinstance(r.rekord_txt, str) else None)):
            if v is not None:
                h[k] = v
        if _num(r.liv_starter) is not None:
            h["liv"] = [_int(r.liv_starter), _int(r.liv_1), _int(r.liv_2), _int(r.liv_3), _int(r.intjanat)]
        plac = _int(r.placering)
        _satt_start(h, r.lopp_id, {
            D: r.datum, BANA: r.bana, DIST: _int(r.avstand) or _int(r.distans),
            METOD: "a" if str(r.startmetod).startswith("auto") else "v" if isinstance(r.startmetod, str) else None,
            SPAR: _int(r.spar), KUSK: r.kusk if isinstance(r.kusk, str) else None,
            PLAC: plac, ODDS: _num(r.slutodds) or _num(r.odds), NR: _int(r.nr)})


def _fran_resultat(reg, data_dir):
    """Hästarnas egna resultatlistor (finns bara under en körning – sparas här för gott)."""
    mapp = Path(data_dir) / "raw" / "hastar"
    if not mapp.exists():
        return
    for f in mapp.glob("*.json"):
        try:
            hid = int(f.stem)
        except ValueError:
            continue
        d = _las_json(f) or {}
        recs = d.get("records") or []
        if not recs:
            continue
        h = reg.setdefault(hid, _ny_hast())
        for r in recs:
            race = r.get("race") or {}
            if race.get("type") == "qualifier" or not race.get("id"):
                continue
            start = r.get("start") or {}
            plac = r.get("place")
            plac = 0 if r.get("disqualified") else _int(plac) if str(plac).isdigit() else 0
            metod = race.get("startMethod")
            _satt_start(h, race["id"], {
                D: r.get("date"), BANA: (r.get("track") or {}).get("name"), DIST: _int(start.get("distance")),
                METOD: "a" if metod == "auto" else "v" if metod else None, SPAR: _int(start.get("postPosition")),
                KUSK: _namn(start.get("driver")), PLAC: plac, GALOPP: 1 if r.get("galloped") else 0,
                KM: _km(r.get("kmTime")), ODDS: round(r["odds"] / 100, 2) if _num(r.get("odds")) and r["odds"] > 100 else None})


def _fran_startlistor(reg, data_dir, idag):
    """Stamtavla, tränare, ägare m.m. ur startlistorna, och kopplingen startnummer -> häst (för botens chans).
    Returnerar {(lopp_id, nr): hast_id}."""
    koppling = {}
    mapp = Path(data_dir) / "raw" / "spel"
    if not mapp.exists():
        return koppling
    for f in sorted(mapp.glob("*.json"), key=lambda x: x.stat().st_mtime):
        d = _las_json(f) or {}
        for lopp in d.get("races") or []:
            lid = lopp.get("id")
            klart = lopp.get("status") == "results"
            for s in lopp.get("starts") or []:
                hast = s.get("horse") or {}
                if not hast.get("id") or not lid:
                    continue
                hid = int(hast["id"])
                koppling[(lid, int(s.get("number") or 0))] = hid
                h = reg.setdefault(hid, _ny_hast())
                h["n"] = hast.get("name") or h["n"]
                ped = hast.get("pedigree") or {}
                for k, v in (("a", hast.get("age")), ("k", {"mare": "sto", "gelding": "valack", "stallion": "hingst"}.get(hast.get("sex"), hast.get("sex"))),
                             ("far", _namn(ped.get("father"))), ("mor", _namn(ped.get("mother"))),
                             ("morfar", _namn(ped.get("grandfather"))), ("tr", _namn(hast.get("trainer"))),
                             ("hem", _namn(hast.get("homeTrack"))), ("ag", _namn(hast.get("owner"))),
                             ("upp", _namn(hast.get("breeder"))), ("farg", hast.get("color"))):
                    if v:
                        h[k] = v
                liv = ((hast.get("statistics") or {}).get("life")) or {}
                if liv.get("starts") is not None:
                    pl = liv.get("placement") or {}
                    h["liv"] = [liv.get("starts"), pl.get("1"), pl.get("2"), pl.get("3"),
                                int((liv.get("earnings") or 0) / 100)]
                start_tid = str(lopp.get("startTime") or "")[:16]
                if not klart and start_tid[:10] >= idag and not s.get("scratched"):
                    h["nasta"] = [start_tid, _namn(lopp.get("track")), lid, int(s.get("number") or 0),
                                  _namn(s.get("driver"))]
                varden = {D: start_tid[:10] or None, BANA: _namn(lopp.get("track")),
                          DIST: _int(s.get("distance")) or _int(lopp.get("distance")),
                          METOD: "a" if lopp.get("startMethod") == "auto" else "v" if lopp.get("startMethod") else None,
                          SPAR: _int(s.get("postPosition")), KUSK: _namn(s.get("driver")), NR: _int(s.get("number"))}
                res = s.get("result") or {}
                if klart and res:
                    fo = _int(res.get("finishOrder") or res.get("place")) or 0
                    varden[PLAC] = 0 if (res.get("disqualified") or fo >= 30) else (_int(res.get("place")) or 0)
                    varden[GALOPP] = 1 if res.get("galloped") else 0
                    varden[KM] = _km(res.get("kmTime"))
                if klart:
                    _satt_start(h, lid, varden)
    return koppling


def _fran_prognoser(reg, data_dir, koppling):
    """Botens chans och marknadens chans före loppet."""
    f = Path(data_dir) / "prognoser.csv"
    if not f.exists():
        return
    pr = pd.read_csv(f).drop_duplicates(["lopp_id", "nr"], keep="last")
    # Koppling från datasetet också (lopp som inte längre finns som rådata)
    for h_id, h in reg.items():
        for s in h["s"]:
            if s[NR] is not None:
                koppling.setdefault((s[LOPP], int(s[NR])), h_id)
    for r in pr.itertuples(index=False):
        hid = koppling.get((r.lopp_id, int(r.nr)))
        if hid is None or hid not in reg:
            continue
        h = reg[hid]
        for s in h["s"]:
            if s[LOPP] == r.lopp_id:
                s[PBOT], s[PODDS] = round(float(r.p), 4), round(float(r.pm), 4)
                break
        else:
            if (h.get("nasta") or [None, None, None])[2] == r.lopp_id:
                h["nasta_p"] = [round(float(r.p), 4), round(float(r.pm), 4)]


# ---------------- bygg ----------------
def _las_befintligt(ut):
    reg = {}
    for f in Path(ut).glob("*.json"):
        if f.stem == "index":
            continue
        for k, v in (_las_json(f) or {}).items():
            reg[int(k)] = v
    return reg


def _sammanfatta(h):
    """Siffror för sökningen och sidans topp."""
    s = [x for x in h["s"] if x[PLAC] is not None]
    n = len(s)
    seger = sum(1 for x in s if x[PLAC] == 1)
    topp3 = sum(1 for x in s if x[PLAC] and 1 <= x[PLAC] <= 3)
    km = [x[KM] for x in s if x[KM]]
    # Mot oddsen: vinster jämfört med vad oddsen sa (oddsets chans efter ATG:s avdrag ≈ 0,85 / odds)
    med_odds = [x for x in s if x[ODDS] and x[ODDS] > 1]
    vantat = sum(0.85 / x[ODDS] for x in med_odds)
    return {"starter": n, "seger": seger, "topp3": topp3, "basta_km": min(km) if km else None,
            "mot_odds": [sum(1 for x in med_odds if x[PLAC] == 1), round(vantat, 2), len(med_odds)]}


def hamta_saknade(klient, reg, max_antal, idag):
    """Hämta resultatlistan för hästar som saknar den eller inte hämtats på en vecka.
    Först hästar som startar snart, sedan de som tävlat senast. Max max_antal per körning (ATG ska inte belastas)."""
    from datetime import timedelta
    gransen = (date.fromisoformat(idag) - timedelta(days=7)).isoformat()
    kandidater = []
    for hid, h in reg.items():
        if (h.get("hamtad") or "") >= gransen:
            continue
        sen = h["s"][0][D] if h.get("s") else ""
        kandidater.append((0 if h.get("nasta") else 1, "" if not sen else sen, hid))
    kandidater.sort(key=lambda x: x[1], reverse=True)    # senast tävlande först ...
    kandidater.sort(key=lambda x: x[0])                    # ... men de som startar snart allra först
    hamtade = 0
    for _, _, hid in kandidater[:max_antal]:
        if klient.hast_resultat(hid) is not None:
            reg[hid]["hamtad"] = idag
            hamtade += 1
    return hamtade


def uppdatera(data_dir="data", ut=UT_MAPP, idag=None, klient=None, hamta=0):
    """Läs alla källor, slå ihop med registret som redan finns och skriv docs/hastar/.
    klient + hamta = N: hämta också resultatlistan för upp till N hästar som saknar den."""
    idag = idag or date.today().isoformat()
    ut = Path(ut)
    ut.mkdir(parents=True, exist_ok=True)
    reg = _las_befintligt(ut)
    fore = {k: json.dumps(v, ensure_ascii=False, sort_keys=True) for k, v in reg.items()}
    for h in reg.values():
        nasta = h.get("nasta")
        if nasta and str(nasta[0])[:10] < idag:      # gammal "nästa start" – loppet är kört
            h.pop("nasta", None)
            h.pop("nasta_p", None)
    _fran_dataset(reg, data_dir)
    koppling = _fran_startlistor(reg, data_dir, idag)
    hamtade = hamta_saknade(klient, reg, hamta, idag) if (klient is not None and hamta) else 0
    _fran_resultat(reg, data_dir)
    _fran_prognoser(reg, data_dir, koppling)
    for h in reg.values():
        h["s"] = sorted(h["s"], key=lambda x: (x[D] or "", x[LOPP] or ""), reverse=True)[:MAX_STARTER]
        h["sum"] = _sammanfatta(h)
    # Skriv bara filer som ändrats (färre ändringar i git)
    andrade = {hid for hid, h in reg.items() if fore.get(hid) != json.dumps(h, ensure_ascii=False, sort_keys=True)}
    filer = {}
    for hid, h in reg.items():
        filer.setdefault(int(hid) % ANTAL_FILER, {})[str(hid)] = h
    skrivna = 0
    for nr, innehall in filer.items():
        if any(int(h) in andrade for h in innehall) or not (ut / f"{nr}.json").exists():
            (ut / f"{nr}.json").write_text(json.dumps(innehall, ensure_ascii=False, separators=(",", ":")),
                                           encoding="utf-8")
            skrivna += 1
    # Index för sökningen: [id, namn, ålder, kön, senaste start, startar snart (tid), starter, segrar]
    index = []
    for hid, h in reg.items():
        if not h.get("n"):
            continue
        sen = h["s"][0][D] if h["s"] else None
        liv = h.get("liv") or []
        index.append([int(hid), h["n"], h.get("a"), (h.get("k") or "")[:1], sen, (h.get("nasta") or [None])[0],
                      liv[0] if liv and liv[0] is not None else h["sum"]["starter"],
                      liv[1] if len(liv) > 1 and liv[1] is not None else h["sum"]["seger"]])
    index.sort(key=lambda x: x[1].lower())
    (ut / "index.json").write_text(json.dumps({"uppdaterad": idag, "hastar": index}, ensure_ascii=False,
                                              separators=(",", ":")), encoding="utf-8")
    return {"hastar": len(index), "andrade": len(andrade), "filer": skrivna, "hamtade": hamtade,
            "med_km": sum(1 for h in reg.values() if h["sum"]["basta_km"]),
            "startar_snart": sum(1 for h in reg.values() if h.get("nasta"))}


if __name__ == "__main__":
    print(uppdatera())
