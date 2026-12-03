"""
Snabbkupongen: hjälper dig att själv lägga botens spel hos ATG när den bestämmer sig 3 min före start.

Flödet för varje lopp där boten hittar ett starkt spel:
  1. Förhandsförslag ~15 min före start. Notisen har knapparna Godkänn och Nej.
  2. Slutbesked 3 min före start:
       SPELA NU – kupongen (häst, spelform, insats, lägsta odds) direkt i notisen.
       STRYK    – oddsen har ändrats och spelet är inte värt det längre.
  3. Efter att du lagt spelet trycker du "Lagt" i notisen. Då vet boten vad du spelat på riktigt.

Boten lägger ALDRIG riktiga spel själv. Pappersspelen fortsätter som vanligt oavsett vad du svarar.
Dina svar skickas till ntfy-ämnet NTFY_AMNE + "-svar" och läses av boten varje minut.
"""
import json
import os
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import requests

import config
import motor

FIL = "kupong.json"
LAGEN = ("ova", "skarp", "av")
_LAGE = None   # läget du valt i appen (sparas i kupong.json). None = config.KUPONG_LAGE


def aktuellt_lage():
    """Övning / skarp / av. Det du valt i appen gäller före config.py."""
    return _LAGE if _LAGE in LAGEN else config.KUPONG_LAGE


def _svar_amne():
    amne = os.environ.get("NTFY_AMNE")
    return f"{amne}-svar" if amne else None


def _vecka(datum_text):
    try:
        return "%d-%02d" % date.fromisoformat(str(datum_text)[:10]).isocalendar()[:2]
    except ValueError:
        return ""


def _slug(bana):
    t = str(bana).lower()
    for a, b in (("å", "a"), ("ä", "a"), ("ö", "o"), ("é", "e"), (" ", "-")):
        t = t.replace(a, b)
    return t


def atg_lank(post):
    """Länk till loppet hos ATG (Vinnare-sidan för banan och loppet)."""
    return f"https://www.atg.se/spel/{str(post['start'])[:10]}/vinnare/{_slug(post['bana'])}/lopp/{post['nr']}"


def rader(an):
    """Botens värdespel i ett lopp -> kupongrader (de starkaste först, högst KUPONG_MAX_RADER)."""
    ut = []
    for s in sorted((an or {}).get("spel", []), key=lambda s: -s["overvarde"]):
        form = s["typ"].replace("-pool", "")
        if form not in config.KUPONG_SPELFORMER or s["overvarde"] < config.KUPONG_MIN_OVERVARDE:
            continue
        if any(r["form"] == form and r["val"] == s["val"] for r in ut):
            continue
        insats = int(min(max(round(s["insats"]), config.MIN_INSATS), config.KUPONG_MAX_INSATS))
        lagsta = (1 + config.MIN_OVERVARDE) / s["chans"] if s["chans"] > 0 else None
        ut.append({"form": form, "val": s["val"], "hast": s.get("hast", ""), "insats": insats,
                   "odds": round(s["odds"], 2), "lagsta_odds": round(lagsta, 2) if lagsta else None,
                   "overvarde": round(s["overvarde"], 3)})
        if len(ut) >= config.KUPONG_MAX_RADER:
            break
    return ut


def rad_text(r):
    hast = f" {r['hast']}" if r["hast"] else ""
    lagsta = f" (inte under {r['lagsta_odds']:.2f})" if r.get("lagsta_odds") else ""
    return f"{r['form']} {r['val']}{hast} – {r['insats']} kr, odds {r['odds']:.2f}{lagsta}"


def kupong_lank(lid, post, steg, med_svar=True):
    """Länk till kupongsidan med hela kupongen i adressen – fungerar direkt, utan att vänta på appen.
    med_svar=False i den publika appen: ditt hemliga ntfy-ämne får aldrig hamna på webbsidan."""
    data = {"id": lid, "steg": steg, "bana": post["bana"], "nr": post["nr"], "start": post["start"],
            "rader": post.get("slut") if steg != "forhand" else post.get("forhand"),
            "svar": _svar_amne() if med_svar else None, "ova": aktuellt_lage() != "skarp", "atg": atg_lank(post)}
    return f"{config.APP_URL}/kupong.html#" + quote(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


class Kupong:
    def __init__(self, data_dir="data"):
        self.fil = Path(data_dir) / FIL
        try:
            self.d = json.loads(self.fil.read_text(encoding="utf-8"))
        except Exception:
            self.d = {}
        self.d.setdefault("lopp", {})
        self.d.setdefault("budgetnotis", [])
        global _LAGE
        _LAGE = self.d.get("lage")

    @property
    def lage(self):
        return aktuellt_lage()

    @property
    def lopp(self):
        return self.d["lopp"]

    def spara(self):
        # Spara bara de senaste 30 dagarna så att filen inte växer för evigt
        grans = (date.today().toordinal() - 30)
        self.d["lopp"] = {k: v for k, v in self.lopp.items()
                          if date.fromisoformat(str(v.get("start", "2000-01-01"))[:10]).toordinal() >= grans}
        self.fil.parent.mkdir(parents=True, exist_ok=True)
        self.fil.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), encoding="utf-8")

    def anvant_veckan(self, vecka):
        """Kronor i spel du godkänt eller lagt den här veckan (räknas mot KUPONG_VECKOBUDGET)."""
        return sum(r["insats"] for p in self.lopp.values()
                   if _vecka(p.get("start")) == vecka and p.get("beslut") == "spela" and p.get("svar") in ("ok", "lagt")
                   for r in p.get("slut", []))

    # ---------- svaren från notiserna ----------
    def las_svar(self):
        """Hämtar dina knapptryck (ok / nej / lagt) och lägesbyten (lage ova / skarp / av) från ntfy.
        Returnerar antal nya svar."""
        global _LAGE
        amne = _svar_amne()
        if not amne:
            return 0
        try:
            r = requests.get(f"https://ntfy.sh/{amne}/json", params={"poll": "1", "since": "12h"}, timeout=10)
            rader_ = [json.loads(x) for x in r.text.splitlines() if x.strip()]
        except (requests.RequestException, ValueError) as e:
            print(f"  (kunde inte läsa svaren: {e})")
            return 0
        nya, nytt_lage = 0, None
        rang = {None: 0, "nej": 1, "ok": 1, "lagt": 2}
        for m in sorted(rader_, key=lambda m: m.get("time", 0)):
            delar = str(m.get("message", "")).strip().split()
            # Övningsläget på/av från appen: "lage ova", "lage skarp" eller "lage av"
            if len(delar) == 2 and delar[0] == "lage" and delar[1] in LAGEN:
                if m.get("time", 0) > self.d.get("lage_tid", 0):
                    self.d["lage_tid"] = m.get("time", 0)
                    if self.d.get("lage") != delar[1]:
                        self.d["lage"] = _LAGE = delar[1]
                        print(f"  Kupongläget bytt till '{delar[1]}' från appen.")
                        nytt_lage = delar[1]
                        nya += 1
                continue
            if len(delar) != 2 or delar[0] not in ("ok", "nej", "lagt") or delar[1] not in self.lopp:
                continue
            post = self.lopp[delar[1]]
            if rang[delar[0]] >= rang.get(post.get("svar"), 0) and post.get("svar") != delar[0]:
                post["svar"] = delar[0]
                post["svar_tid"] = datetime.fromtimestamp(m.get("time", 0)).strftime("%H:%M")
                nya += 1
        if nytt_lage:   # en bekräftelse i mobilen, för det senaste valet
            motor.notis("Kupongläge: " + {"ova": "ÖVNING PÅ", "skarp": "ÖVNING AV – skarpt läge",
                                          "av": "kupongen avstängd"}[nytt_lage],
                        {"ova": "Notiserna märks ÖVNING. Lägg inga riktiga spel.",
                         "skarp": "Notiserna är skarpa från och med nu. Spela bara för pengar du har råd att förlora.",
                         "av": "Inga kupong-notiser skickas förrän du slår på dem igen i appen."}[nytt_lage],
                        prio="default", taggar=("gear",))
        return nya

    # ---------- notiserna ----------
    def _knappar(self, lid, post, steg):
        amne = _svar_amne()
        svara = lambda etikett, ord_: {"action": "http", "label": etikett, "url": f"https://ntfy.sh/{amne}",
                                       "method": "POST", "body": f"{ord_} {lid}", "clear": True}
        visa = {"action": "view", "label": "Visa kupong", "url": self.kupong_lank(lid, post, steg)}
        if steg == "forhand":
            return [svara("Godkänn", "ok"), svara("Nej", "nej"), visa]
        return [visa, svara("Lagt ✓", "lagt"), {"action": "view", "label": "Öppna ATG", "url": atg_lank(post)}]

    def kupong_lank(self, lid, post, steg):
        return kupong_lank(lid, post, steg)

    def _rubrik(self, text):
        return ("ÖVNING – " if self.lage != "skarp" else "") + text

    def forhand(self, l, an):
        """Förhandsförslag ~15 min före start. Returnerar True om ett förslag skickades/sparades."""
        lid = l["lopp_id"]
        if self.lage == "av" or lid in self.lopp:
            return False
        rr = rader(an)
        if not rr:
            return False
        post = {"bana": l["bana"], "nr": l["nr"], "start": str(l["starttid"])[:19], "forhand": rr,
                "forhand_tid": motor.nu().strftime("%H:%M"), "svar": None, "beslut": None, "slut": []}
        self.lopp[lid] = post
        kl = post["start"][11:16]
        motor.notis(self._rubrik(f"Förslag: {l['bana']} lopp {l['nr']} kl {kl}"),
                    "\n".join(rad_text(r) for r in rr) +
                    f"\n\nGodkänn nu – då får du SPELA NU {config.SPELA_FORE_MIN} min före start.",
                    prio="high", knappar=self._knappar(lid, post, "forhand"),
                    klick=self.kupong_lank(lid, post, "forhand"), taggar=("horse", "bell"))
        return True

    def slutbesked(self, l, an):
        """Körs när boten bestämmer sig (3 min före start): SPELA NU eller STRYK."""
        lid = l["lopp_id"]
        if self.lage == "av":
            return None
        self.las_svar()
        post = self.lopp.get(lid)
        rr = rader(an) if an and not an.get("for_lite_pengar") else []
        if post is None:
            if not rr:
                return None
            post = self.lopp[lid] = {"bana": l["bana"], "nr": l["nr"], "start": str(l["starttid"])[:19],
                                     "forhand": [], "forhand_tid": None, "svar": None, "beslut": None, "slut": []}
        if post.get("beslut"):
            return post["beslut"]
        post["slut_tid"] = motor.nu().strftime("%H:%M")
        post["slut"] = rr
        kl = post["start"][11:16]
        namn = f"{l['bana']} lopp {l['nr']} kl {kl}"
        if post.get("svar") == "nej":
            post["beslut"] = "nej"
            return "nej"
        if not rr:
            post["beslut"] = "stryk"
            motor.notis(self._rubrik(f"STRYK – {namn}"),
                        "Oddsen har ändrats, så spelet är inte värt det längre. Lägg inget spel.",
                        prio="high", taggar=("x",))
            return "stryk"
        vecka = _vecka(post["start"])
        if (post.get("svar") == "ok" and
                self.anvant_veckan(vecka) + sum(r["insats"] for r in rr) > config.KUPONG_VECKOBUDGET):
            post["beslut"] = "budget"
            if vecka not in self.d["budgetnotis"]:
                self.d["budgetnotis"].append(vecka)
                motor.notis(self._rubrik("Veckobudgeten är nådd"),
                            f"Du har godkänt spel för {self.anvant_veckan(vecka)} kr den här veckan "
                            f"(gräns {config.KUPONG_VECKOBUDGET} kr). Boten skickar inga fler SPELA NU förrän på måndag.",
                            prio="default", taggar=("no_entry",))
            return "budget"
        post["beslut"] = "spela"
        godkant = post.get("svar") == "ok"
        andrat = post["forhand"] and [(r["form"], r["val"]) for r in rr] != [(r["form"], r["val"]) for r in post["forhand"]]
        rubrik = ("SPELA NU – " if godkant else "SPELA NU? (inte förhandsgodkänt) – ") + namn
        text = "\n".join(rad_text(r) for r in rr)
        if andrat:
            text += "\n\nOBS: kupongen har ändrats sedan förslaget."
        text += f"\nSumma: {sum(r['insats'] for r in rr)} kr. Tryck 'Lagt ✓' när du har spelat."
        motor.notis(self._rubrik(rubrik), text, prio="urgent" if godkant else "high",
                    knappar=self._knappar(lid, post, "slut"), klick=self.kupong_lank(lid, post, "slut"),
                    taggar=("horse", "rotating_light") if godkant else ("horse",))
        return "spela"


def ovning():
    """Skickar ett påhittat förslag och SPELA NU direkt, så att du kan öva på flödet och ta tid."""
    from datetime import timedelta
    k = Kupong.__new__(Kupong)
    k.fil, k.d = Path("/dev/null"), {"lopp": {}, "budgetnotis": []}
    start = motor.nu() + timedelta(minutes=config.SPELA_FORE_MIN)
    l = {"lopp_id": "ovning_" + start.strftime("%H%M%S"), "bana": "Solvalla", "nr": 5,
         "starttid": start.strftime("%Y-%m-%dT%H:%M:%S")}
    an = {"for_lite_pengar": False, "spel": [
        {"typ": "Vinnare", "val": "4", "hast": "Övningshästen", "chans": 0.25, "odds": 5.6, "overvarde": 0.4, "insats": 30},
        {"typ": "Plats", "val": "4", "hast": "Övningshästen", "chans": 0.55, "odds": 2.3, "overvarde": 0.26, "insats": 20}]}
    k.forhand(l, an)
    print("Förhandsförslaget skickat. SPELA NU kommer om 30 sekunder ...")
    motor.sov(30)
    k.lopp[l["lopp_id"]]["svar"] = "ok"
    k.slutbesked(l, an)
    print("Klart! Ta tid från SPELA NU tills du har kupongen framför dig i ATG-appen.")
