"""
Inställningar för ATG-boten. Ändra gärna här – allt är förklarat.
Siffror markerade KONTROLLERA bör du dubbelkolla på atg.se (spelregler ändras ibland).
"""

# ---- Pengar (låtsaspengar i pappersläget) ----
BANKRULLE_START = 1000          # kr du "låtsas" börja med
KELLY_ANDEL = 0.25              # hur stor del av Kelly-insatsen vi vågar (0.25 = försiktigt)
MAX_INSATS_ANDEL = 0.03         # aldrig mer än 3 % av bankrullen på ett enskilt spel
MIN_INSATS = 10                 # ATG:s minsta insats på Vinnare/Plats (KONTROLLERA)
MAX_SYSTEM_ANDEL = 0.05         # max 5 % av bankrullen per V-system i pappersspelet

# ---- När är ett spel "värt" det? ----
MIN_OVERVARDE = 0.10            # spela bara om förväntat värde är minst +10 % (p * odds - 1 >= 0.10)
MIN_OMSATTNING = 50000          # kr i vinnarpoolen innan boten litar på oddsen (tidiga odds är brus)
MIN_SANNOLIKHET = 0.04          # ignorera hästar som modellen ger under 4 % chans (för osäkert)
MAX_KVOT_SPEL = 2.0             # spela aldrig när boten tror mer än 2 gånger marknadens chans. Så stora skillnader
                                # har i test nästan alltid varit botens misstag, inte värde (träffade långt under väntat)
MAX_ODDS = {"Vinnare": 20.0, "Plats": 6.0}   # spela aldrig långskott över de här oddsen. Gäller tills boten
                                # räknat fram egna tak ur alla lopp (data/oddstak.json, görs vid varje omträning).
                                # Skäl: på 62 000 hästar kom hästar med platsodds 10–20 topp 3 bara i 4 % av fallen
                                # (oddsen lovade 8 %) – långskott är kraftigt överskattade av alla, även marknaden
ODDSTAK_KVOT = 0.8              # ett oddsintervall är spelbart om hästarna där träffar minst 80 % av vad oddsen lovar
FAST_INSATSBAS = True           # True = insatsen räknas på startkassan, aldrig på en kassa som växt av tur.
                                # Då mäter pappersspelet botens skicklighet och inte hur stor kassan råkat bli

SPELBANK = 10000                # låtsaskronor som insatserna får räknas på när FAST_INSATSBAS är på. Pappersspelet ska aldrig
                                # stanna för att kassan är under noll (hände 19–21 dec 2026) – då slutar boten samla facit.
                                # Den riktiga kassan i appen påverkas inte: hela förlusten syns

# ---- Automatläget (GitHub) ----
SPELFONSTER_MIN = 14            # pappersspela lopp som startar inom så många minuter
SYSTEM_BUDGET = 200             # kr per V-system i automatläget
SPELA_FORE_MIN = 3              # vaktläget lägger ALLA spel (lopp och V-system) när det är så här många minuter kvar – sista oddsen = bäst underlag för lärandet
ODDSLOGG_FRAN_MIN = 30          # börja logga odds varje minut så här långt före start
# ---- Värdeläget: billigt V-system med spikar som få andra spelat ----
VARDELAGE = True                # True = bygg och pappersspela även ett billigt värdesystem på varje V-omgång
VARDE_BUDGET = 50               # kr högst per värdesystem (billigt = få hästar, stor vinst om det går in)
VARDE_VIKT = 2.5                # hur hårt systemet jagar understreckade hästar (Balanserad = 1, Skrällvänlig = 2)
VARDE_MIN_KVOT = 1.0            # lägg bara till hästar där botens chans är minst lika stor som streckprocenten
VARDE_MAX_KVOT = 2.0            # räkna aldrig med mer än 2 gånger streckets chans (större skillnad = oftast botens misstag)
VARDESPIK_KVOT = 1.2            # en spik räknas som värdespik när boten tror minst 20 % mer än strecket
VARDESPIK_MIN_P = 0.25          # ... och ger hästen minst 25 % chans (annars är det en skräll, inte en spik)
SYSTEM_BARA_JACKPOTT = False    # False = pappersspela V-system på alla omgångar (mer data att lära sig av); True = bara jackpott
KORSPOOL_OVERVARDE = 0.15       # korspool-spel kräver minst +15 % enligt marknadens egna vinnarodds
MAX_KOMBO_PER_LOPP = 1          # högst så många Trio- (och Tvilling-) spel per lopp. Flera kombinationer i samma lopp
                                # hänger ihop: de ger mer slump men nästan ingen ny kunskap
NOTISER_PA = False              # huvudbrytare: False = boten skickar inga mobilnotiser alls (True = slå på igen)
NOTIS_OVERVARDE = 0.30          # skicka mobilnotis när ett spel har minst +30 % övervärde
AI_MODELL = "claude-haiku-5-5"  # billig och snabb modell för att läsa ATG:s kommentarer

# ---- Snabbkupongen: hjälper DIG lägga botens spel själv (boten lägger aldrig riktiga spel) ----
KUPONG_LAGE = "ova"             # Startläge – byts enklast med knappen i appen (fliken Kupong). "ova" = övning: notiserna märks ÖVNING, lägg inget riktigt spel.
                                # "skarp" = när pappersspelet gått plus över flera hundra spel och du vill spela på riktigt.
                                # "av" = inga kupong-notiser alls.
APP_URL = "https://fredriklofsten.github.io/atg-bot"
FORSLAG_FORE_MIN = 15           # förhandsförslag så här många minuter före start (Godkänn / Nej i notisen)
FORSLAG_MIN_OMSATTNING = 15000  # vid förhandsförslaget är potten mindre – boten nöjer sig med så här mycket
KUPONG_MIN_OVERVARDE = 0.20     # bara spel med minst +20 % övervärde hamnar på kupongen
KUPONG_MAX_RADER = 3            # högst så många spel per lopp på kupongen (färre = hinns med på 3 min)
KUPONG_SPELFORMER = ["Vinnare", "Plats", "Trio", "Tvilling"]
KUPONG_MAX_INSATS = 50          # kr per spel på kupongen
KUPONG_VECKOBUDGET = 300        # kr per vecka (mån–sön). När godkända spel når hit skickas inga fler SPELA NU.

# ---- Vinstavdrag (den del ATG/staten behåller) ----
AVDRAG = {
    "vinnare": 0.15, "plats": 0.15,         # 85 % återbetalning
    "tvilling": 0.20, "trio": 0.20,         # KONTROLLERA
    "V85": 0.35, "V86": 0.35, "V64": 0.35, "V65": 0.35,
    "GS75": 0.35, "V75": 0.35, "V5": 0.35, "V4": 0.35, "V3": 0.35, "dd": 0.25, "ld": 0.25,  # KONTROLLERA
}   # OBS: boten använder hellre ATG:s egen siffra (returnToPlayer) när den finns

# ---- Radpris för systemspel (kr per rad) KONTROLLERA ----
# Radpriser enligt ATG (kontrollerat 2026-12-19). V3 = 10 kr och V4 = 2 kr per rad –
# ATG:s utdelning gäller per sådan rad, så fel radpris här ger fel vinst i pappersspelen.
RADPRIS = {"V85": 0.5, "V86": 0.25, "V64": 1.0, "V65": 1.0, "GS75": 1.0, "V75": 0.5,
           "V5": 1.0, "V4": 2.0, "V3": 10.0, "dd": 5.0, "ld": 5.0}

# ---- Vilka spel boten samlar data från och ger tips på ----
SYSTEMSPEL = ["V85", "V86", "V64", "V65", "GS75", "V75", "V5", "V4", "V3", "dd", "ld"]
LOPPSPEL = ["vinnare", "plats", "trio", "tvilling"]
LANDER = ["SE"]                 # bara svenska banor som standard (lägg till "NO", "FI" om du vill)
SPORT = "trot"                  # "trot" = trav, "gallop" = galopp. Modellen är byggd för trav.

# ---- Plats: hur många placeringar som betalas (KONTROLLERA) ----
def plats_antal(antal_startande: int) -> int:
    if antal_startande >= 8:
        return 3
    if antal_startande >= 5:
        return 2
    return 0  # inget platsspel

# ---- Teknik ----
PAUS_MELLAN_ANROP = 0.6         # sekunder mellan anrop till ATG – var snäll mot deras server
# ---- Trädmodellen (LightGBM) i huvudmodellen ----
TRADMODELL = True               # av: huvudmodellen blir den raka modellen igen
TRAD_BETA = (1.0, 0.6, 0.4)     # hur mycket segern, andraplatsen och tredjeplatsen väger när trädet lär sig
TRAD_MAX_OMGANGAR = 3000        # tak; valideringen stoppar oftast långt tidigare
TRAD_PARAM = dict(learning_rate=0.03, num_leaves=15, min_data_in_leaf=200, feature_fraction=0.6,
                  bagging_fraction=0.8, bagging_freq=1, lambda_l2=10.0, num_threads=2, seed=1)

L2_STRAFF = 1.0                 # hur hårt modellen hålls tillbaka från att överanpassa
