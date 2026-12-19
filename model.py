"""
Botens hjärna: en "betingad logit"-modell (samma grundidé som Bill Benter använde i Hongkong).

Steg 1 – Fundamental modell: lär sig hur mycket varje egenskap (spår, kusk, form ...)
         påverkar chansen att vinna, jämfört med de andra hästarna i SAMMA lopp.
Steg 2 – Kombination: blandar steg 1 med marknadens odds. Marknaden vet mycket,
         så vi låter datan avgöra hur mycket vi ska lita på oss själva.

Steg 1b – Trädmodell (LightGBM, om TRADMODELL är på): hittar samband mellan egenskaper
         (t.ex. spår × distans × startmetod) som den raka modellen inte kan se. Den lär sig av
         hela målgången (etta, tvåa, trea – "rangordnad logit"), inte bara vem som vann.
         Trädets poäng blir en tredje röst i steg 2.

Resultat: en vinstchans per häst som summerar till 100 % i varje lopp.
"""
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

import config
from features import FEATURES, FORHANDSVIKT, forbered_X


MIN_LOPP_EGEN_VIKT = 300   # så många lopp med data krävs innan modellen själv väger in en ny signal

# ---------------- matematiken ----------------
def _grupper(lopp_ids):
    """Index där varje nytt lopp börjar (datan måste vara sorterad på lopp)."""
    lopp_ids = np.asarray(lopp_ids)
    start = np.r_[0, np.flatnonzero(lopp_ids[1:] != lopp_ids[:-1]) + 1]
    return start


def softmax_per_lopp(poang, start):
    mx = np.maximum.reduceat(poang, start)
    langd = np.diff(np.r_[start, len(poang)])
    e = np.exp(poang - np.repeat(mx, langd))
    summa = np.add.reduceat(e, start)
    return e / np.repeat(summa, langd)


def anpassa_logit(X, y, start, l2):
    """Hitta vikter w som maximerar sannolikheten för de faktiska vinnarna."""
    def kostnad(w):
        p = softmax_per_lopp(X @ w, start)
        ll = np.sum(np.log(np.clip(p[y == 1], 1e-12, None)))
        grad = -(X.T @ (y - p)) + 2 * l2 * w
        return -ll + l2 * w @ w, grad
    res = minimize(kostnad, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B")
    return res.x


def plac_matris(df, K=3):
    """Y[:, k] = 1 för hästen som kom k+1. Ett lopp räknas i steg k bara om placeringarna 1..k+1
    är entydiga (dött lopp eller saknade placeringar gör att loppet stannar vid steget innan)."""
    p = pd.to_numeric(df["placering"], errors="coerce").fillna(0).values if "placering" in df else np.zeros(len(df))
    start = _grupper(df["lopp_id"].values)
    langd = np.diff(np.r_[start, len(df)])
    Y = np.zeros((len(df), K))
    ok = np.ones(len(start), bool)
    for k in range(K):
        Y[:, k] = (p == k + 1)
        ok &= np.add.reduceat(Y[:, k], start) == 1
        Y[:, k] *= np.repeat(ok, langd)
    return Y


def _trad_X(X, start):
    """Trädets indata: egenskaperna, skillnaden mot loppets snitt, samma skillnad i standardavvikelser
    och antal hästar – så att trädet ser hästen jämfört med just det här fältet."""
    langd = np.diff(np.r_[start, len(X)])
    snitt = np.repeat(np.add.reduceat(X, start, axis=0) / langd[:, None], langd, axis=0)
    kv = np.repeat(np.add.reduceat(X ** 2, start, axis=0) / langd[:, None], langd, axis=0)
    sd = np.sqrt(np.maximum(kv - snitt ** 2, 1e-9))
    return np.c_[X, X - snitt, (X - snitt) / sd, np.repeat(langd, langd)]


def _rang_mal(start, n, Y, beta):
    """Målfunktion för LightGBM: rangordnad logit (Plackett–Luce) på topp len(beta).
    Steg k väljer bland hästarna som inte redan placerats; beta[k] < 1 gör att plats 2 och 3
    väger mindre än segern (de är mer slump – samma rabatt som Benter använde)."""
    langd = np.diff(np.r_[start, n])
    kvar = [np.ones(n)]
    for k in range(1, len(beta)):
        kvar.append(kvar[-1] * (1 - Y[:, k - 1]))
    aktiv = [np.repeat(np.add.reduceat(Y[:, k], start) > 0, langd) for k in range(len(beta))]

    def mal(s, _ds):
        g, h = np.zeros(n), np.zeros(n)
        for k, b in enumerate(beta):
            m = kvar[k] * aktiv[k]
            z = np.where(m > 0, b * s, -1e9)
            mx = np.maximum.reduceat(z, start)
            e = np.where(m > 0, np.exp(z - np.repeat(mx, langd)), 0.0)
            sm = np.add.reduceat(e, start)
            p = e / np.repeat(np.where(sm > 0, sm, 1), langd)
            g += b * (p - Y[:, k]) * m
            h += b * b * p * (1 - p) * m
        return g, np.maximum(h, 1e-6)
    return mal


def trana_trad(X, df, start, antal=None, val=None):
    """Tränar trädmodellen. val = (X, df, start) för att hitta antal omgångar (stoppar när
    valideringen slutar bli bättre). Returnerar (booster, antal omgångar)."""
    import lightgbm as lgb
    T = _trad_X(X, start)
    Y = plac_matris(df, len(config.TRAD_BETA))
    par = dict(config.TRAD_PARAM, objective=_rang_mal(start, len(T), Y, config.TRAD_BETA), verbose=-1)
    ds = lgb.Dataset(T, df["vann"].values, free_raw_data=False)
    if val is None:
        b = lgb.train(par, ds, int(antal or config.TRAD_MAX_OMGANGAR))
        return b, int(antal or config.TRAD_MAX_OMGANGAR)
    Xv, dv, sv = val
    yv = dv["vann"].values == 1

    def matt(s, _ds):
        return "loglik", float(np.mean(np.log(np.clip(softmax_per_lopp(s, sv)[yv], 1e-12, None)))), True
    b = lgb.train(par, ds, config.TRAD_MAX_OMGANGAR, valid_sets=[lgb.Dataset(_trad_X(Xv, sv), dv["vann"].values, reference=ds)],
                  feval=matt, callbacks=[lgb.early_stopping(100, verbose=False)])
    return b, int(b.best_iteration or config.TRAD_MAX_OMGANGAR)


def rena_lopp(df):
    """Behåll bara lopp med exakt en vinnare och minst 4 hästar.
    Hästar utan placering (galopp, diskad, bruten) startade och förlorade – de ska vara kvar i loppet.
    Tas de bort ser de andra hästarna ut att ha bättre chans än oddsen säger, och testet blir för snällt."""
    df = df.copy()
    df["vann"] = pd.to_numeric(df["vann"], errors="coerce").fillna(0)
    ok = df.groupby("lopp_id")["vann"].transform("sum") == 1
    ok &= df.groupby("lopp_id")["nr"].transform("count") >= 4
    return df[ok].sort_values(["datum", "lopp_id", "nr"]).reset_index(drop=True)


def marknads_p(df):
    """Marknadens sannolikhet ur vinnaroddsen (normaliserad till 100 % per lopp).
    Saknas odds används streckprocent."""
    odds = pd.to_numeric(df["odds"], errors="coerce")
    inv = 1 / odds.where((odds > 1) & (odds < 99.9))   # 99.99 = "inga pengar på hästen ännu"
    if "streck" in df:
        inv = inv.fillna(pd.to_numeric(df["streck"], errors="coerce") / 100)
    inv = inv.fillna(inv.groupby(df["lopp_id"]).transform("min")).fillna(0.01).clip(lower=0.002)
    return (inv / inv.groupby(df["lopp_id"]).transform("sum")).astype(float)


# ---------------- modellen ----------------
class Modell:
    def __init__(self):
        self.w1 = None
        self.w2 = None
        self.medel = None
        self.std = None
        self.antal_med = {}     # hur många lopp som har data för de nya egenskaperna
        self.l2 = config.L2_STRAFF
        self.avstangda = []     # egenskaper som AI-forskaren stängt av
        self.plats_vikt = None  # hur egen platschans blandas med platspotten (lärs i trana)
        self.tranad_till = None # sista dagen modellen tränats på (för säkerhetsspärren)
        self.anvand_trad = False  # sätts av 'bot.py trana' för huvudmodellen (arenans varianter förblir raka)
        self.trad = None        # LightGBM-booster (trädmodellen) eller None
        self.trad_omgangar = None

    def _maskera(self, df):
        if not self.avstangda:
            return df
        df = df.copy()
        for c in self.avstangda:
            df[c] = 0.0
        return df

    def features_namn(self):
        return list(FEATURES)

    def _p_linjar(self, df):
        X, _, _ = forbered_X(self._maskera(df), self.medel, self.std)
        return softmax_per_lopp(X @ self.w1, _grupper(df["lopp_id"].values))

    def trad_poang(self, df):
        X, _, _ = forbered_X(self._maskera(df), self.medel, self.std)
        return self.trad.predict(_trad_X(X, _grupper(df["lopp_id"].values)), raw_score=True)

    def p_fundamental(self, df):
        """Botens egen analys (utan oddsen): trädmodellen om den finns, annars den raka modellen."""
        if self.trad is not None:
            return softmax_per_lopp(self.trad_poang(df), _grupper(df["lopp_id"].values))
        return self._p_linjar(df)

    def forklara(self, df, antal=3):
        """Varför tror boten som den gör? Per häst: egenskaperna som drar mest upp/ner jämfört med
        de andra hästarna i loppet. Returnerar lista (en per rad) av [(egenskap, bidrag), ...]."""
        X, _, _ = forbered_X(self._maskera(df), self.medel, self.std)
        start = _grupper(df["lopp_id"].values)
        if self.trad is not None:
            # trädets bidrag per egenskap (SHAP), de tre kolumnerna för samma egenskap summeras
            c = self.trad.predict(_trad_X(X, start), pred_contrib=True)[:, :-1]
            n = X.shape[1]
            bidrag = c[:, :n] + c[:, n:2 * n] + c[:, 2 * n:3 * n]
        else:
            bidrag = X * self.w1                               # poäng per egenskap
        langd = np.diff(np.r_[start, len(df)])
        snitt = np.repeat(np.add.reduceat(bidrag, start, axis=0) / langd[:, None], langd, axis=0)
        rel = bidrag - snitt                                   # jämfört med de andra i loppet
        xsnitt = np.repeat(np.add.reduceat(X, start, axis=0) / langd[:, None], langd, axis=0)
        hog = X - xsnitt                                       # >0: hästen har högre värde än fältet
        ut = []
        for rad, h in zip(rel, hog):
            ordning = np.argsort(-np.abs(rad))
            ut.append([(FEATURES[j], float(rad[j]), 1 if h[j] > 0 else -1)
                       for j in ordning[:antal] if abs(rad[j]) >= 0.12])
        return ut

    def forklara_snitt(self, df):
        """Trädmodellen: snittbidrag per egenskap (storlek) med tecken efter om ett högre värde än
        fältets drar chansen upp (+) eller ner (−). Används i appens lista över vad som betyder mest."""
        X, _, _ = forbered_X(self._maskera(df), self.medel, self.std)
        start = _grupper(df["lopp_id"].values)
        c = self.trad.predict(_trad_X(X, start), pred_contrib=True)[:, :-1]
        n = X.shape[1]
        bidrag = c[:, :n] + c[:, n:2 * n] + c[:, 2 * n:3 * n]
        langd = np.diff(np.r_[start, len(X)])
        rel = X - np.repeat(np.add.reduceat(X, start, axis=0) / langd[:, None], langd, axis=0)
        ut = {}
        for j, f in enumerate(FEATURES):
            styrka = float(np.mean(np.abs(bidrag[:, j])))
            kor = np.corrcoef(rel[:, j], bidrag[:, j])[0, 1] if rel[:, j].std() > 0 and bidrag[:, j].std() > 0 else 0.0
            ut[f] = styrka * (1 if (kor if np.isfinite(kor) else 0) >= 0 else -1)
        return ut

    def p_slutlig(self, df):
        """Botens vinstchans per häst. df måste vara sorterad på lopp_id."""
        pf = self._p_linjar(df)
        pm = marknads_p(df).values
        Z = np.c_[np.log(np.clip(pf, 1e-6, None)), np.log(np.clip(pm, 1e-6, None))]
        if self.trad is not None:
            Z = np.c_[Z[:, :1], self.trad_poang(df), Z[:, 1:]]
        poang = Z @ self.w2
        # Nya signaler utan tillräcklig historik: försiktig förhandsvikt tills modellen lärt sig själv
        for f, vikt in FORHANDSVIKT.items():
            if self.antal_med.get(f, 0) < MIN_LOPP_EGEN_VIKT and f in df:
                poang = poang + vikt * pd.to_numeric(df[f], errors="coerce").fillna(0).values
        return softmax_per_lopp(poang, _grupper(df["lopp_id"].values))

    def trana(self, df, visa=True):
        df = rena_lopp(df)
        for c in FEATURES:
            if c not in df:
                df[c] = np.nan if c not in ("rorelse_saknas", "ai_saknas", "vila_saknas") else 1
        self.antal_med = {f: int(df.loc[df[f + "_saknas"] == 0, "lopp_id"].nunique()) if f + "_saknas" in df else 0
                          for f in FORHANDSVIKT}
        lopp = df["lopp_id"].unique()
        if len(lopp) < 200:
            print(f"OBS: bara {len(lopp)} lopp. Modellen blir bättre med 2000+ lopp (kör 'samla' fler dagar).")
        # Tidsordning: lär på det gamla, testa på det nya (som i verkligheten)
        n1, n2 = int(len(lopp) * 0.6), int(len(lopp) * 0.8)
        del1 = df[df.lopp_id.isin(lopp[:n1])]
        del2 = df[df.lopp_id.isin(lopp[n1:n2])]
        test = df[df.lopp_id.isin(lopp[n2:])]

        X1, self.medel, self.std = forbered_X(self._maskera(del1))
        self.w1 = anpassa_logit(X1, del1["vann"].values, _grupper(del1["lopp_id"].values), self.l2)
        self.trad = None
        if self.anvand_trad:
            X2, _, _ = forbered_X(self._maskera(del2), self.medel, self.std)
            self.trad, self.trad_omgangar = trana_trad(X1, del1, _grupper(del1["lopp_id"].values),
                                                       val=(X2, del2, _grupper(del2["lopp_id"].values)))

        pf2 = self._p_linjar(del2)
        Z2 = np.c_[np.log(pf2), np.log(marknads_p(del2).values)]
        if self.trad is not None:
            Z2 = np.c_[Z2[:, :1], self.trad_poang(del2), Z2[:, 1:]]
        self.w2 = anpassa_logit(Z2, del2["vann"].values, _grupper(del2["lopp_id"].values), 0.01)
        self.plats_vikt = anpassa_plats(_plats_tabell(del2, self.p_slutlig(del2))) or self.plats_vikt

        rapport = self.utvardera(test)
        # Träna om steg 1 på allt utom testet så att modellen är så färsk som möjligt
        alla = df[df.lopp_id.isin(lopp[:n2])]
        self.tranad_till = str(alla["datum"].max())[:10]
        # med trädmodell behålls medel/std från del 1, så att trädets och blandningens skala inte flyttar sig
        if self.trad is not None:
            Xa, _, _ = forbered_X(self._maskera(alla), self.medel, self.std)
        else:
            Xa, self.medel, self.std = forbered_X(self._maskera(alla))
        self.w1 = anpassa_logit(Xa, alla["vann"].values, _grupper(alla["lopp_id"].values), self.l2)
        if self.trad is not None:
            # lite fler omgångar än valideringen valde, eftersom datan nu är större
            self.trad, _ = trana_trad(Xa, alla, _grupper(alla["lopp_id"].values), antal=int(self.trad_omgangar * 1.15))
            rapport["trad_omgangar"] = int(self.trad_omgangar * 1.15)
        rapport["antal_lopp"] = int(len(lopp))
        if visa:
            skriv_rapport(rapport, self)
        return rapport

    def utvardera(self, test):
        y = test["vann"].values == 1
        pm = marknads_p(test).values
        pf = self.p_fundamental(test)
        ps = self.p_slutlig(test)
        r = {
            "testlopp": int(test["lopp_id"].nunique()),
            "loglik_marknad": float(np.mean(np.log(pm[y]))),
            "loglik_fundamental": float(np.mean(np.log(pf[y]))),
            "loglik_bot": float(np.mean(np.log(ps[y]))),
        }
        if self.trad is not None:
            r["loglik_linjar"] = float(np.mean(np.log(self._p_linjar(test)[y])))
        # Simulera: spela 10 kr Vinnare där boten ser övervärde (slutodds)
        odds = test["odds"].values
        ev = ps * odds - 1
        for troskel in (0.0, 0.1, 0.2, 0.3):
            spel = (ev > troskel) & (ps >= config.MIN_SANNOLIKHET) & np.isfinite(odds)
            insats = 10 * spel.sum()
            vinst = 10 * (odds * (spel & y)).sum()
            r[f"sim_{int(troskel*100)}"] = {"spel": int(spel.sum()), "insats": float(insats),
                                           "tillbaka": float(vinst),
                                           "roi": float((vinst - insats) / insats) if insats else 0.0}
        r.update(self._sim_spelodds(test))
        r.update(utvardera_plats(_plats_tabell(test, ps), self.plats_vikt))
        return r

    def _sim_spelodds(self, test):
        """Ärligt test: boten bestämmer sig på oddsen som loggades ~3 min före start (det den vet
        när den spelar) och får betalt efter slutoddsen (så fungerar ATG:s pooler)."""
        from features import las_spelodds
        logg = las_spelodds()
        tidiga = pd.Series([logg.get((l, int(n))) for l, n in zip(test["lopp_id"], test["nr"])],
                           index=test.index, dtype=float)
        # bara lopp där nästan alla hästar har loggade odds
        tackning = tidiga.notna().groupby(test["lopp_id"]).transform("mean")
        t = test[tackning >= 0.8].copy()
        ut = {"sim_logg_lopp": int(t["lopp_id"].nunique())}
        if t.empty:
            return ut
        slut = pd.to_numeric(t["odds"], errors="coerce").values
        t["odds"] = tidiga[t.index].fillna(t["odds"])
        ps = self.p_slutlig(t)
        y = t["vann"].values == 1
        ev = ps * t["odds"].values - 1
        for troskel in (0.0, 0.1, 0.2, 0.3):
            spel = (ev > troskel) & (ps >= config.MIN_SANNOLIKHET) & np.isfinite(slut)
            insats = 10 * spel.sum()
            vinst = 10 * (slut * (spel & y)).sum()
            ut[f"sim_logg_{int(troskel*100)}"] = {"spel": int(spel.sum()), "insats": float(insats),
                                                  "tillbaka": float(vinst),
                                                  "roi": float((vinst - insats) / insats) if insats else 0.0}
        return ut

    def spara(self, fil="models/modell.json"):
        Path(fil).parent.mkdir(parents=True, exist_ok=True)
        Path(fil).write_text(json.dumps({
            "features": FEATURES, "w1": list(self.w1), "w2": list(self.w2),
            "medel": self.medel.to_dict(), "std": self.std.to_dict(), "antal_med": self.antal_med,
            "l2": self.l2, "avstangda": self.avstangda,
            "plats_vikt": list(self.plats_vikt) if self.plats_vikt is not None else None,
            "tranad_till": self.tranad_till, "trad_omgangar": self.trad_omgangar,
            "trad_fil": Path(fil).name.replace(".json", "_trad.txt.gz") if self.trad is not None else None},
            indent=1), encoding="utf-8")
        tf = Path(fil).with_name(Path(fil).name.replace(".json", "_trad.txt.gz"))
        if self.trad is not None:
            with gzip.open(tf, "wt", encoding="utf-8", compresslevel=9) as f:
                f.write(self.trad.model_to_string())
        elif tf.exists():
            tf.unlink()

    @classmethod
    def ladda(cls, fil="models/modell.json"):
        d = json.loads(Path(fil).read_text(encoding="utf-8"))
        m = cls()
        if d["features"] != FEATURES:
            raise SystemExit("Modellen är tränad med andra egenskaper – kör 'python bot.py trana' igen.")
        m.w1, m.w2 = np.array(d["w1"]), np.array(d["w2"])
        m.medel, m.std = pd.Series(d["medel"]), pd.Series(d["std"])
        m.antal_med = d.get("antal_med", {})
        m.l2, m.avstangda = d.get("l2", config.L2_STRAFF), d.get("avstangda", [])
        m.plats_vikt = tuple(d["plats_vikt"]) if d.get("plats_vikt") else None
        m.tranad_till = d.get("tranad_till")
        m.trad_omgangar = d.get("trad_omgangar")
        if d.get("trad_fil"):
            import lightgbm as lgb
            with gzip.open(Path(fil).with_name(d["trad_fil"]), "rt", encoding="utf-8") as f:
                m.trad = lgb.Booster(model_str=f.read())
            m.anvand_trad = True
        if len(m.w2) != (3 if m.trad is not None else 2):
            raise SystemExit("Modellfilen och trädfilen passar inte ihop – kör 'python bot.py trana' igen.")
        return m


# ---------------- Plats: lär hur egen chans blandas med platspotten ----------------
def _plats_tabell(df, p):
    """En rad per häst: egen platschans (Harville), platspottens chans, platsodds och om hästen kom topp k."""
    import strategy
    delar = []
    start = _grupper(df["lopp_id"].values)
    slut = np.r_[start[1:], len(df)]
    plac = pd.to_numeric(df.get("placering"), errors="coerce").values if "placering" in df else None
    podds = pd.to_numeric(df.get("plats_odds"), errors="coerce").values if "plats_odds" in df else None
    if plac is None or podds is None:
        return pd.DataFrame()
    for a, b in zip(start, slut):
        k = config.plats_antal(b - a)
        if k < 2:
            continue
        q = strategy.plats_marknad(list(podds[a:b]), k)
        if q is None:
            continue
        v = plac[a:b]
        delar.append(pd.DataFrame({"egen": strategy.topp_k(p[a:b], k), "pott": q, "odds": podds[a:b],
                                   "topp": (v >= 1) & (v <= k)}))
    return pd.concat(delar, ignore_index=True) if delar else pd.DataFrame()


def anpassa_plats(t):
    """Logistisk regression: logit(topp k) ~ egen + pott. Returnerar (a, b, c) eller None vid för lite data."""
    if t.empty or len(t) < 2000:
        return None
    lg = lambda x: np.log(np.clip(x, 1e-4, 0.999) / (1 - np.clip(x, 1e-4, 0.999)))
    X = np.c_[lg(t.egen.values), lg(t.pott.values), np.ones(len(t))]
    y = t.topp.values.astype(float)

    def kostnad(w):
        z = X @ w
        p = 1 / (1 + np.exp(-z))
        return (-np.sum(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12)) + 0.5 * w @ w,
                X.T @ (p - y) + w)
    w = minimize(kostnad, np.array([0.5, 0.5, 0.0]), jac=True, method="L-BFGS-B").x
    return tuple(float(x) for x in w)


def utvardera_plats(t, vikt):
    """Platsspel på testloppen: Harville ensam mot blandningen med platspotten (10 kr per spel, +10 %)."""
    import strategy
    if t.empty:
        return {}
    ut = {}
    y = t.topp.values
    for namn, p in (("plats_egen", t.egen.values), ("plats_blandad", strategy.plats_blanda(t.egen.values, t.pott.values, vikt))):
        p = np.clip(p, 1e-4, 0.999)
        spel = (p * t.odds.values - 1 >= config.MIN_OVERVARDE) & (p >= config.MIN_SANNOLIKHET) & np.isfinite(t.odds.values)
        n = int(spel.sum())
        tillbaka = float(10 * t.odds.values[spel & y].sum())
        ut[namn] = {"loglik": float(np.mean(np.where(y, np.log(p), np.log(1 - p)))), "spel": n,
                    "insats": 10.0 * n, "tillbaka": tillbaka, "roi": (tillbaka - 10 * n) / (10 * n) if n else 0.0}
    return ut


def skriv_rapport(r, m):
    print(f"\n=== Träningsrapport ({r['testlopp']} testlopp som modellen aldrig sett) ===")
    print("Hur bra gissar vi vinnaren? (högre = bättre, närmare 0)")
    print(f"  Marknaden (oddsen):       {r['loglik_marknad']:.4f}")
    print(f"  Bara egen analys:          {r['loglik_fundamental']:.4f}")
    if "loglik_linjar" in r:
        print(f"    (varav raka modellen:    {r['loglik_linjar']:.4f} – trädmodellen används som egen analys)")
    print(f"  Boten (egen + marknad):    {r['loglik_bot']:.4f}")
    if r["loglik_bot"] > r["loglik_marknad"]:
        print("  -> Boten slår marknaden en aning. Bra tecken, men kräver mer test.")
    else:
        print("  -> Boten slår INTE marknaden ännu. Samla mer data innan du litar på den.")
    print("\nSimulerat Vinnare-spel, 10 kr per spel, på slutodds:")
    for k in ("sim_0", "sim_10", "sim_20", "sim_30"):
        s = r[k]
        print(f"  övervärde > {k[4:]:>2} %: {s['spel']:5d} spel, insats {s['insats']:8.0f} kr, "
              f"tillbaka {s['tillbaka']:8.0f} kr, ROI {s['roi']*100:+.1f} %")
    print("  VARNING: simuleringen ovan använder slutoddsen, som du inte vet när du spelar.")
    n = r.get("sim_logg_lopp", 0)
    print(f"\nÄrligt test: beslut på oddsen 3 min före start, betalt efter slutodds ({n} lopp med oddslogg):")
    if n < 300:
        print(f"  För få lopp ännu ({n} av minst 300). Vaktläget samlar fler varje dag.")
    for k in ("sim_logg_0", "sim_logg_10", "sim_logg_20", "sim_logg_30"):
        if k in r:
            s = r[k]
            print(f"  övervärde > {k[9:]:>2} %: {s['spel']:5d} spel, insats {s['insats']:8.0f} kr, "
                  f"tillbaka {s['tillbaka']:8.0f} kr, ROI {s['roi']*100:+.1f} %")
    if "plats_blandad" in r:
        print("\nPlats på testloppen (10 kr per spel med +10 % övervärde):")
        for k, namn in (("plats_egen", "bara Harville"), ("plats_blandad", "blandad med platspotten")):
            s = r[k]
            print(f"  {namn:24s} {s['spel']:5d} spel, ROI {s['roi']*100:+.1f} %, loglik {s['loglik']:.4f}")
    print("\nVad modellen lärt sig (positivt = ökar vinstchansen):")
    vikter = sorted(zip(FEATURES, m.w1), key=lambda t: -abs(t[1]))
    for namn, w in vikter[:12]:
        print(f"  {namn:20s} {w:+.3f}")
    if m.trad is not None:
        print(f"  Blandning: rak modell {m.w2[0]:.2f}, trädmodell {m.w2[1]:.2f}, marknad {m.w2[-1]:.2f}")
    else:
        print(f"  Blandning: egen analys {m.w2[0]:.2f}, marknad {m.w2[1]:.2f}")
