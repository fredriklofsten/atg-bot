"""
Bygger webbappen i docs/ av botens data: Översikt, Kupong, Lopp, Veckan, Hästar, Arenan, Facit (utveckling) och Hjälp.
Rena HTML-filer – GitHub Pages visar dem i mobilen.
"""
import json
import math
from datetime import datetime
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

import config
from papper import Papperskassa

ETIKETT = {
    "auto": "Autostart", "spar_inner": "Innerspår (auto)", "spar_ytter": "Ytterspår 6–8 (auto)",
    "andra_led": "Andra ledet (auto)", "volt_spar_dalig": "Ytterspår på volten", "tillagg_20m": "Tillägg (per 20 m)",
    "alder": "Ålder", "ar_3": "3-åring", "hingst": "Hingst", "sto": "Sto", "log_intjanat": "Intjänade pengar",
    "log_starter": "Antal starter", "seger_pct": "Segerprocent", "topp3_pct": "Topp 3-procent",
    "log_per_start": "Pengar per start", "ar_seger_pct": "Årets segrar", "ar_starter_log": "Årets starter",
    "ar_form_saknas": "Ingen start i år", "rekord_km": "Rekordtid", "rekord_saknas": "Saknar rekord",
    "rekord_rel": "Långsammare rekord än fältet", "kusk_seger_pct": "Kuskens segerprocent",
    "kusk_starter_log": "Kuskens antal starter", "tranare_seger_pct": "Tränarens segerprocent",
    "barfota_fram": "Barfota fram", "barfota_bak": "Barfota bak", "skobyte": "Skobyte",
    "amerikansk_vagn": "Amerikansk vagn", "log_snittodds5": "Snittodds senaste 5", "snittodds_saknas": "Ny häst (inga odds)",
    "startpoang": "Startpoäng", "lang_distans": "Lång distans", "kort_distans": "Kort distans",
}

CSS = """
:root{--bg:#f1f4ef;--paper:#fff;--ink:#16261d;--soft:#4f6157;--line:#d8e0d6;--up:#2b8a3e;--down:#c92a2a;
--acc:#1f7a4d;--gold:#d08c00;--track:#e4ebe2;--chip:#eef3ec}
@media (prefers-color-scheme:dark){:root{--bg:#0e1712;--paper:#16231b;--ink:#e6efe8;--soft:#a6b8ac;--line:#28392e;
--up:#51cf66;--down:#ff8787;--acc:#4cc38a;--gold:#f2b84b;--track:#223228;--chip:#1d2c23}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "Figtree",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.top{background:var(--ink);color:var(--bg);padding:14px 20px}
@media (prefers-color-scheme:dark){.top{background:#07100b;color:var(--ink)}}
.top-in{max-width:680px;margin:auto;display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand{font:800 20px/1 "Bricolage Grotesque",sans-serif;letter-spacing:-.01em}
.top small{opacity:.75;font-size:14px}
main{max-width:680px;margin:auto;padding:8px 20px 60px}
section{padding:28px 0;border-bottom:1px solid var(--line)}
section:last-child{border-bottom:0}
h1,h2,h3{font-family:"Bricolage Grotesque",sans-serif;line-height:1.1;margin:0 0 10px}
h1{font-size:clamp(40px,11vw,58px);font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
h2{font-size:24px;font-weight:800}
h3{font-size:17px;font-weight:700;margin:0}
p{margin:0 0 12px;max-width:62ch}
.kicker{color:var(--soft);font-size:15px;margin-bottom:6px}
.lede{font-size:18px;color:var(--soft)}
.note{font-size:15px;color:var(--soft)}
.up{color:var(--up)}.down{color:var(--down)}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0 6px}
.stat{background:var(--paper);border-radius:14px;padding:12px 14px}
.stat b{display:block;font:800 22px/1.1 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums}
.stat span{font-size:14px;color:var(--soft)}
.chart{background:var(--paper);border-radius:14px;padding:14px 10px 6px;margin-top:14px}
.chart svg{display:block;width:100%;height:auto}
.cards{display:grid;gap:14px;margin-top:16px}
.card{background:var(--paper);border-radius:14px;padding:14px 16px}
.card-head{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:10px}
.time{font:800 20px/1 "Bricolage Grotesque",sans-serif;color:var(--acc);font-variant-numeric:tabular-nums}
.horse{display:grid;grid-template-columns:28px 1fr 56px;gap:8px;align-items:center;margin:7px 0;font-size:15px}
.nr{font:800 15px/1 "Bricolage Grotesque",sans-serif;background:var(--chip);border-radius:7px;text-align:center;padding:5px 0}
.bar{height:8px;background:var(--track);border-radius:4px;position:relative;margin-top:4px}
.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:4px;background:var(--acc)}
.bar u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--gold);text-decoration:none}
.pct{text-align:right;font-variant-numeric:tabular-nums;font-weight:700}
.bet{border-left:5px solid var(--gold);background:var(--chip);border-radius:10px;padding:9px 12px;margin-top:10px;font-size:15px}
.bet b{font-weight:700}
.chip{display:inline-block;font-size:13px;font-weight:700;padding:2px 9px;border-radius:999px;background:var(--chip);color:var(--soft)}
.chip.vunnen{background:color-mix(in srgb,var(--up) 18%,transparent);color:var(--up)}
.chip.förlorad{background:color-mix(in srgb,var(--down) 15%,transparent);color:var(--down)}
.chip.öppen{background:color-mix(in srgb,var(--gold) 20%,transparent);color:var(--gold)}
.list{list-style:none;padding:0;margin:14px 0 0}
.list li{display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid var(--line);font-size:15px}
.list li:last-child{border-bottom:0}
.list .r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.sys{font:700 16px/1.4 ui-monospace,Menlo,Consolas,monospace;background:var(--chip);border-radius:10px;padding:10px 12px;margin:8px 0;word-break:break-word}
.legend{font-size:13px;color:var(--soft);display:flex;gap:14px;margin-top:6px}
.legend i{display:inline-block;width:12px;height:8px;border-radius:3px;background:var(--acc);margin-right:5px}
.legend u{display:inline-block;width:3px;height:12px;background:var(--gold);margin-right:5px;vertical-align:-2px}
table.nw td,table.nw th{white-space:nowrap;padding:8px 4px}
table.nw{font-size:14px}
.tabwrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:15px;margin-top:12px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 6px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
th{font-weight:600;color:var(--soft);font-size:13px}
.warn{background:color-mix(in srgb,var(--down) 12%,var(--paper));border-radius:12px;padding:12px 14px;margin-top:14px}
.empty{color:var(--soft);font-style:italic}
nav.tabs{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
nav.tabs div{max-width:680px;margin:auto;display:flex;gap:6px;overflow-x:auto;padding:10px 20px;scrollbar-width:none}
nav.tabs a{flex:none;text-decoration:none;color:var(--ink);background:var(--paper);border-radius:999px;padding:7px 14px;
font-size:15px;font-weight:600}
nav.tabs a:active{background:var(--chip)}
section{scroll-margin-top:60px}
.nu{background:var(--paper);border-radius:14px;padding:14px 16px;margin:18px 0 4px;font-size:16px}
.nu b{font-weight:700}
.plain{font-size:16px;margin:0 0 4px}
.plain b{font-weight:700}
details{background:var(--paper);border-radius:12px;padding:12px 14px;margin:8px 0}
details summary{cursor:pointer;font-weight:700;list-style:none}
details summary::-webkit-details-marker{display:none}
details summary::before{content:"＋ ";color:var(--acc)}
details[open] summary::before{content:"－ "}
details p{margin:8px 0 0;color:var(--soft);font-size:15px}
body{padding-bottom:84px}
:root{--s1:#1f7a4d;--s2:#c27c00;--s3:#2f6fd0;--s4:#a23bb8;--s5:#7a8580}
@media (prefers-color-scheme:dark){:root{--s1:#2e9a66;--s2:#b9852a;--s3:#5b95e8;--s4:#c77ddc;--s5:#97a39c}}
.bottom{position:fixed;left:0;right:0;bottom:0;z-index:9;background:var(--paper);border-top:1px solid var(--line);
padding-bottom:env(safe-area-inset-bottom)}
.bottom div{max-width:680px;margin:auto;display:grid;grid-template-columns:repeat(8,1fr)}
.bottom a{display:flex;flex-direction:column;align-items:center;gap:2px;padding:9px 0 10px;text-decoration:none;
color:var(--soft);font-size:11px;font-weight:600;min-width:0;overflow:hidden}
.bottom a span{font-size:21px;line-height:1}
.bottom a.aktiv{color:var(--acc)}
.knapp{display:inline-block;margin-top:12px;text-decoration:none;background:var(--acc);color:#fff;font-weight:700;
border-radius:999px;padding:9px 16px;font-size:15px}
.race{background:var(--paper);border-radius:14px;margin:10px 0;padding:0}
.race>summary{padding:13px 16px;list-style:none;cursor:pointer}
.race>summary::-webkit-details-marker{display:none}
.race>summary::before,.race[open]>summary::before{content:none!important}
.race[open]>summary{border-bottom:1px solid var(--line)}
.rhead{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.rbody{padding:4px 16px 14px}
.starter{border-bottom:1px solid var(--line);padding:11px 0}
.starter:last-child{border-bottom:0}
.srad{display:grid;grid-template-columns:30px 1fr auto;gap:10px;align-items:start}
.sinfo{font-size:13.5px;color:var(--soft);line-height:1.45}
.sinfo b{color:var(--ink);font-weight:600}
.odds{text-align:right;font-variant-numeric:tabular-nums;font-size:14px;color:var(--soft);white-space:nowrap}
.odds b{display:block;font:800 17px/1.2 "Bricolage Grotesque",sans-serif;color:var(--ink)}
.skal{margin-top:6px;display:flex;flex-wrap:wrap;gap:5px}
.skal span{font-size:12.5px;padding:2px 8px;border-radius:999px;background:var(--chip)}
.skal .plus{color:var(--up)}.skal .minus{color:var(--down)}
.vinst{background:color-mix(in srgb,var(--up) 14%,var(--paper))}
.dag{margin:22px 0 4px;font:800 18px/1.2 "Bricolage Grotesque",sans-serif}
.figur{background:var(--paper);border-radius:14px;padding:14px 12px 10px;margin-top:14px}
.figur h3{margin:0 4px 2px}
.figur .note{margin:0 4px 6px}
.figur svg{display:block;width:100%;height:auto;overflow:visible}
.figur svg text{font:11px "Figtree",sans-serif;fill:var(--soft)}
.figur svg .lbl{font-weight:700}
.tag{font-size:12px;font-weight:700;padding:1px 7px;border-radius:999px;background:var(--chip);color:var(--soft);white-space:nowrap}
.tag.up{color:var(--up)}.tag.down{color:var(--down)}
.rb{display:grid;grid-template-columns:118px 1fr 64px;gap:8px;align-items:center;margin:9px 0;font-size:14.5px}
.rb .zon{position:relative;height:18px;background:var(--track);border-radius:5px}
.rb .zon:before{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;width:2px;background:var(--soft);opacity:.6}
.rb .zon i{position:absolute;top:2px;bottom:2px;border-radius:3px}
.rb .zon i.plus{background:var(--up);left:50%}
.rb .zon i.minus{background:var(--down);right:50%}
.rb .v{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
.rb.bas{opacity:.8}
.pengar{background:var(--paper);border-radius:14px;padding:6px 16px;margin:14px 0 4px}
.pengar .rad{display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid var(--line);font-size:16px}
.pengar .rad:last-child{border-bottom:0}
.pengar .rad b{font:800 19px/1.2 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums;white-space:nowrap}
.pengar .rad.summa{border-top:2px solid var(--ink);border-bottom:0}
.pengar small{display:block;color:var(--soft);font-size:13.5px}
.klartext{background:color-mix(in srgb,var(--acc) 10%,var(--paper));border-radius:12px;padding:12px 14px;margin:12px 0 4px;font-size:16px}
.klartext p{margin:0 0 6px}.klartext p:last-child{margin:0}
ol.steg{margin:10px 0 0;padding-left:22px;font-size:15.5px}
ol.steg li{margin:6px 0}
.vad{margin:8px 0 0;background:transparent;padding:0}
.vad summary{font-weight:600;font-size:14.5px;color:var(--acc)}
.vad summary::before{content:"ⓘ "!important}
.vad p{font-size:14.5px}
.kup{border-radius:16px;padding:16px;margin:16px 0 6px;background:var(--paper);border:3px solid var(--line)}
.kup.spela{border-color:var(--up)}.kup.stryk{border-color:var(--down)}.kup.forhand{border-color:var(--gold)}
.kup .banner{font:800 26px/1.1 "Bricolage Grotesque",sans-serif;margin:0 0 4px}
.kup .spela-t{color:var(--up)}.kup .stryk-t{color:var(--down)}.kup .forhand-t{color:var(--gold)}
.kup .ned{font:800 44px/1 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums;margin:6px 0 2px}
.krad{background:var(--chip);border-radius:12px;padding:12px 14px;margin:10px 0;display:grid;grid-template-columns:1fr auto;gap:4px 10px}
.krad .f{font:800 22px/1.15 "Bricolage Grotesque",sans-serif}
.krad .i{font:800 22px/1.15 "Bricolage Grotesque",sans-serif;text-align:right;white-space:nowrap}
.krad .h{font-size:16px}.krad .o{font-size:14px;color:var(--soft);text-align:right;white-space:nowrap}
.knappar{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px}
.knappar button,.knappar a{font:700 17px/1 "Figtree",sans-serif;border:0;border-radius:12px;padding:15px 10px;text-align:center;
text-decoration:none;background:var(--chip);color:var(--ink);cursor:pointer}
.knappar .ja{background:var(--up);color:#fff}.knappar .nej{background:var(--down);color:#fff}.knappar .atg{background:var(--acc);color:#fff}
.knappar .hel{grid-column:1/-1}
.ova{display:inline-block;background:var(--gold);color:#fff;font-weight:800;font-size:13px;border-radius:999px;padding:3px 10px;margin-bottom:8px}
.matare{height:14px;background:var(--track);border-radius:7px;overflow:hidden;margin:8px 0 4px}
.matare i{display:block;height:100%;background:var(--acc);border-radius:7px}
/* Vinst/förlust per spel */
.summa-dag{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0 4px}
.summa-dag div{background:var(--paper);border-radius:12px;padding:10px 12px;text-align:center}
.summa-dag b{display:block;font:800 22px/1.1 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums}
.summa-dag span{font-size:13px;color:var(--soft)}
.netto-dag{border-radius:14px;padding:14px 16px;margin:8px 0 4px;font-size:17px;display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.netto-dag b{font:800 26px/1 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums;white-space:nowrap}
.netto-dag.vann{background:color-mix(in srgb,var(--up) 14%,var(--paper))}
.netto-dag.forlust{background:color-mix(in srgb,var(--down) 12%,var(--paper))}
.list li.spel{border-left:6px solid var(--line);padding:10px 10px 10px 12px;border-radius:4px}
.list li.spel>span:first-child{min-width:0}
.list li.spel.vann{border-left-color:var(--up);background:color-mix(in srgb,var(--up) 8%,transparent)}
.list li.spel.forlust{border-left-color:var(--down)}
.list li.spel.vantar{border-left-color:var(--gold)}
.res-stor{font:800 20px/1.1 "Bricolage Grotesque",sans-serif;font-variant-numeric:tabular-nums}
.res-etikett{display:block;font-size:12px;font-weight:800;letter-spacing:.04em}
.bet.vann{border-left-color:var(--up)}.bet.forlust{border-left-color:var(--down)}
.bet .res{display:block;font-weight:800;margin-top:4px}
/* Övningsläge på/av */
.vaxel{display:flex;justify-content:space-between;align-items:center;gap:14px;background:var(--paper);border-radius:14px;padding:14px 16px;margin:10px 0}
.vaxel b{font-size:17px}.vaxel small{display:block;color:var(--soft);font-size:14px}
.brytare{flex:none;width:64px;height:36px;border-radius:18px;border:0;background:var(--track);position:relative;cursor:pointer;padding:0}
.brytare::after{content:"";position:absolute;top:4px;left:4px;width:28px;height:28px;border-radius:50%;background:#fff;
box-shadow:0 1px 3px rgba(0,0,0,.3);transition:left .15s}
.brytare[aria-checked=true]{background:var(--gold)}.brytare[aria-checked=true]::after{left:32px}
.brytare.gron[aria-checked=true]{background:var(--acc)}
.lagebanner{border-radius:12px;padding:12px 14px;margin-top:10px;font-weight:700}
.lagebanner.ova{background:color-mix(in srgb,var(--gold) 18%,var(--paper))}
.lagebanner.skarp{background:color-mix(in srgb,var(--down) 14%,var(--paper))}
.lagebanner.av{background:var(--chip)}
.bekrafta{background:color-mix(in srgb,var(--down) 12%,var(--paper));border-radius:12px;padding:12px 14px;margin-top:10px}
.bekrafta button{border:0;border-radius:999px;padding:9px 16px;font:700 15px "Figtree",sans-serif;margin:8px 8px 0 0;cursor:pointer}
.bekrafta .ja{background:var(--down);color:#fff}.bekrafta .nej{background:var(--chip);color:var(--ink)}
"""


def kr(x):
    return f"{x:,.0f} kr".replace(",", " ")


def krt(x):
    """Kronor med tecken: +1 200 kr / −300 kr."""
    return ("+" if x >= 0 else "−") + kr(abs(x))


def _pc(p):
    """Procent i klartext – en decimal för små chanser så 1,4 % och 2,1 % inte båda blir '1–2 %'."""
    return (f"{p*100:.1f}".replace(".", ",") if p < 0.1 else f"{p*100:.0f}") + " %"


def vad(fraga, svar):
    """Liten hopfällbar förklaring: ⓘ Vad betyder det?"""
    return f'<details class="vad"><summary>{fraga}</summary><p>{svar}</p></details>'


def _pengar_html(r, rubrik="Sedan start"):
    """Satsat, tillbaka och vinst/förlust i klartext. r = avgjorda spel."""
    ins = float(r.insats.sum()) if len(r) else 0.0
    tillb = float(r.utbetalning.sum()) if len(r) else 0.0
    netto = tillb - ins
    vunna = int((r.status == "vunnen").sum()) if len(r) else 0
    hundra = tillb / ins * 100 if ins else 0
    html = (f'<div class="pengar"><p class="kicker" style="margin:10px 0 0">{rubrik}</p>'
            f'<div class="rad"><span>Satsat<small>{len(r)} avgjorda spel</small></span><b>{kr(ins)}</b></div>'
            f'<div class="rad"><span>Fått tillbaka<small>{vunna} av {len(r)} spel vann</small></span><b>{kr(tillb)}</b></div>'
            f'<div class="rad summa"><span><b style="font:inherit;font-weight:700">{"Vinst" if netto >= 0 else "Förlust"}</b></span>'
            f'<b class="{"up" if netto >= 0 else "down"}">{krt(netto)}</b></div></div>')
    if ins:
        html += (f'<div class="klartext"><p>💡 För varje <b>100 kr</b> boten satsat har den fått tillbaka '
                 f'<b class="{"up" if hundra >= 100 else "down"}">{hundra:.0f} kr</b>.</p>'
                 + (f'<p>Boten vinner sällan ({vunna / len(r) * 100:.0f} % av spelen) men när den vinner betalar det mycket – '
                    'mest Trio med höga odds. Därför går kassan i hopp: många små förluster och några stora vinster.</p>'
                    if len(r) and vunna / len(r) < 0.2 else "")
                 + '</div>')
    return html


def _resultat(insats, status, utbetalning, kronor=None):
    """Tydligt resultat för ett spel: (klass, etikett, belopp-html, detalj).
    kronor = räkna om till en annan insats (t.ex. kupongens) med samma utdelning per krona."""
    kronor = insats if kronor is None else kronor
    if status == "vunnen":
        fick = utbetalning / insats * kronor if insats else 0.0
        return "vann", "VANN", krt(fick - kronor), f"satsade {kr(kronor)} · fick {kr(fick)}"
    if status == "förlorad":
        return "forlust", "FÖRLUST", krt(-kronor), f"satsade {kr(kronor)} · fick 0 kr"
    return "vantar", "VÄNTAR", "", f"satsat {kr(kronor)} · resultat efter loppet"


def _summa_html(avg, oppna, rubrik):
    """Översikt: vunna / förlorade / väntar + netto i stor text."""
    vunna = int((avg.status == "vunnen").sum()) if len(avg) else 0
    netto = float(avg.utbetalning.sum() - avg.insats.sum()) if len(avg) else 0.0
    html = ('<div class="summa-dag">'
            f'<div><b class="up">{vunna}</b><span>vann</span></div>'
            f'<div><b class="down">{len(avg) - vunna}</b><span>förlorade</span></div>'
            f'<div><b>{oppna}</b><span>väntar</span></div></div>')
    if len(avg):
        html += (f'<div class="netto-dag {"vann" if netto >= 0 else "forlust"}"><span>{rubrik}: '
                 f'{"vinst" if netto >= 0 else "förlust"}</span><b class="{"up" if netto >= 0 else "down"}">{krt(netto)}</b></div>')
    return html


def _spel_rad(r, med_datum=False):
    klass, etikett, belopp, detalj = _resultat(float(r.insats), r.status, float(r.utbetalning or 0))
    hast = r.kommentar if isinstance(r.kommentar, str) and "värdeindex" not in r.kommentar else ""
    tid = str(r.skapad)[5:10].replace("-", "/") + " " if med_datum else ""
    farg = {"vann": "up", "forlust": "down"}.get(klass, "")
    return (f'<li class="spel {klass}"><span>{kr(r.insats)} på {_klartext(r.typ, r.val, hast)}<br><span class="note">'
            f'{escape(TYPNAMN.get(str(r.typ), str(r.typ)))} · {escape(_plats_text(r))} · {tid}{str(r.skapad)[11:16]}<br>'
            f'{detalj}</span></span>'
            f'<span class="r"><span class="res-etikett {farg}">{etikett}</span>'
            f'<span class="res-stor {farg}">{belopp or "⏳"}</span></span></li>')


def _kurva(df):
    """SVG-linje för bankrullen över tid."""
    r = df[df.status.isin(["vunnen", "förlorad"])].copy()
    if len(r) < 2:
        return '<p class="empty">Kurvan dyker upp när boten har rättat några spel.</p>'
    r["netto"] = r.utbetalning - r.insats
    r = r.sort_values("skapad")
    y = [config.BANKRULLE_START] + list(config.BANKRULLE_START + r.netto.cumsum())
    lo, hi = min(y + [config.BANKRULLE_START]), max(y + [config.BANKRULLE_START])
    if hi - lo < 1:
        hi = lo + 1
    W, H, P = 640, 180, 8
    pts = [(P + i * (W - 2 * P) / (len(y) - 1), P + (hi - v) * (H - 2 * P) / (hi - lo)) for i, v in enumerate(y)]
    linje = " ".join(f"{x:.1f},{v:.1f}" for x, v in pts)
    yb = P + (hi - config.BANKRULLE_START) * (H - 2 * P) / (hi - lo)
    farg = "var(--up)" if y[-1] >= config.BANKRULLE_START else "var(--down)"
    return (f'<div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Bankrullen över tid">'
            f'<line x1="{P}" x2="{W-P}" y1="{yb:.1f}" y2="{yb:.1f}" stroke="var(--soft)" stroke-dasharray="4 5" opacity=".5"/>'
            f'<polyline points="{linje}" fill="none" stroke="{farg}" stroke-width="3" stroke-linejoin="round"/></svg>'
            f'<div class="legend">Streckad linje = startkassan {kr(config.BANKRULLE_START)}</div></div>')


def _plats_text(r):
    """'2026-11-08_14_10' -> 'lopp 10'. 'V85_2026-11-14_14_5' -> 'V85'."""
    lid = r.lopp_id if isinstance(r.lopp_id, str) and r.lopp_id else ""
    if lid:
        return f"lopp {lid.split('_')[-1]}"
    return str(r.spel_id).split("_")[0]


TYPNAMN = {"Plats-pool": "Plats (korspool)", "Trio-pool": "Trio (korspool)", "Tvilling-pool": "Tvilling (korspool)"}


def _klartext(typ, val, hast=""):
    """Gör om ett spel till en mening alla förstår."""
    bas = str(typ).split("-")[0]
    namn = f" {escape(str(hast))}" if hast and str(hast) != "nan" else ""
    if bas == "Vinnare":
        return f"att <b>{escape(str(val))}{namn}</b> vinner"
    if bas == "Plats":
        return f"att <b>{escape(str(val))}{namn}</b> kommer topp 3"
    if bas == "Trio":
        return "att ordningen blir <b>" + " → ".join(escape(x) for x in str(val).split("-")) + "</b>"
    if bas == "Tvilling":
        a = str(val).split("-")
        return f"att <b>{escape(a[0])} och {escape(a[-1])}</b> blir etta och tvåa (valfri ordning)"
    return f"alla avdelningar rätt i <b>{escape(str(typ))}</b>"


def _hast_rad(nr, namn, p, streck=None, skala=1.0, rorelse=None, ai=None):
    bredd = min(p / skala, 1) * 100
    markor = f'<u style="left:{min(streck / skala, 1) * 100:.1f}%"></u>' if streck is not None else ""
    extra = ""
    if rorelse is not None and abs(rorelse) >= 0.1:
        extra += (f' <span class="tag up">▲ spelas ner</span>' if rorelse > 0
                  else f' <span class="tag down">▼ spelas upp</span>')
    if ai:
        extra += f' <span class="tag">AI {ai:+.0f}</span>'
    return (f'<div class="horse"><span class="nr">{nr}</span><div>{escape(str(namn))}{extra}'
            f'<div class="bar"><i style="width:{bredd:.1f}%"></i>{markor}</div></div>'
            f'<span class="pct">{p*100:.0f} %</span></div>')


def _lopp_kort(an):
    tid = str(an["start"])[11:16]
    huvud = (f'<div class="card-head"><h3>{escape(an["bana"])} · lopp {an["nr"]}</h3>'
             f'<span class="time">{tid}</span></div>')
    if an["for_lite_pengar"]:
        return (f'<div class="card">{huvud}<p class="note">För lite pengar i poolen än '
                f'({kr(an["omsattning"])}). Odds så tidigt är opålitliga – boten tittar igen närmare start.</p></div>')
    rader = "".join(_hast_rad(f["nr"], f["hast"], f["p"], skala=max(an["favoriter"][0]["p"], 0.01),
                              rorelse=f.get("rorelse"), ai=f.get("ai"))
                    for f in an["favoriter"][:3])
    pengar = [r for r in an.get("rorelser", []) if r["rorelse"] > 0]
    if pengar:
        rader += ('<p class="note" style="margin:8px 0 0">💰 Pengar strömmar in på: '
                  + ", ".join(f'{r["nr"]} {escape(r["hast"])} (odds −{(1 - math.exp(-r["rorelse"]))*100:.0f} %)'
                              for r in pengar) + '</p>')
    spel = "".join(
        f'<div class="bet"><p class="plain">{"🔀 " if "-pool" in s["typ"] else ""}Satsar <b>{s["insats"]} kr</b> på '
        f'{_klartext(s["typ"], s["val"], s["hast"])}.</p>'
        f'<span class="note">Går det in får boten <b>{kr(s["insats"] * s["odds"])}</b> tillbaka (odds {s["odds"]:.2f}). '
        f'Boten tror att chansen är <b>{_pc(s["chans"])}</b>, oddset räknar med bara {_pc(1 / s["odds"])}. '
        f'Har boten rätt blir varje satsad 100 kr i snitt <b>{100 * (1 + s["overvarde"]):.0f} kr</b>.</span></div>'
        for s in an["spel"][:5]) or ('<p class="note" style="margin-top:8px">Inget spel här – oddsen är inte '
                                     'tillräckligt bra. Att avstå är också ett beslut.</p>')
    return f'<div class="card">{huvud}{rader}{spel}<p class="note" style="margin:8px 0 0">Analyserad {an.get("analyserad","")}</p></div>'


def _varde_html(an):
    """Värdeläget: billigt system med spikar som få andra spelat."""
    vs = an.get("system", {}).get("Värde")
    if not vs:
        return ""
    bra = vs["vardeindex"] >= an["kravs"]
    spikar = vs.get("vardespikar") or []
    sp = ("".join(f'<li>Avd {x["avd"]}: <b>{x["nr"]} {escape(x["hast"])}</b> – boten tror {_pc(x["p"])}, '
                  f'bara {_pc(x["streck"])} har spelat den</li>' for x in spikar)
          if spikar else "")
    return (f'<div class="bet" style="margin-top:12px"><p class="plain">💎 <b>Värdeläget</b>: '
            f'<b>{vs["rader"]:.0f} rader för {kr(vs["kostnad"])}</b></p>'
            f'<div class="sys">{escape(vs["val"].replace("/", " / "))}</div>'
            + (f'<p class="note" style="margin:6px 0 2px">Värdespikar (spikar som få andra spelat):</p><ul class="note">{sp}</ul>'
               if sp else '<p class="note">Inga tydliga värdespikar i den här omgången.</p>')
            + f'<span class="note">Värdeindex <b class="{"up" if bra else "down"}">{vs["vardeindex"]:.2f}</b> '
            f'· chans alla rätt {vs["traffchans"]*100:.3f} %. '
            + ("Pappersspelas, så att facit visar om värdeläget fungerar." if (bra and an["odds_oppna"]) else
               "Pappersspelas inte – för lite värde eller för tidigt.") + '</span>'
            + vad("Vad är värdeläget?", "Ett billigt system som bara tar med hästar där boten tror mer än folket. "
                  "Träffar det får du dela potten med få andra, så vinsten blir stor. Det träffar sällan, så det behövs "
                  "hundratals omgångar på papper innan facit säger något.") + '</div>')


def _system_kort(an):
    tid = str(an["start"])[11:16]
    sy = an["system"]["Balanserad"]
    avd = ""
    for a in an["avdelningar"]:
        topp = a["hastar"][:3]
        skala = max(max(h["p"] for h in topp), max(h["streck"] for h in topp), 0.01)
        avd += (f'<p class="kicker" style="margin:14px 0 2px">Avd {a["avd"]}{" · spikkandidat" if a["spik"] else ""}</p>'
                + "".join(_hast_rad(h["nr"], h["hast"], h["p"], h["streck"], skala) for h in topp))
    status = ("" if an["odds_oppna"] else
              '<p class="note">Tidigt läge: oddsen är inte mogna, chanserna bygger på streck + egen analys.</p>')
    if an.get("jackpott"):
        status += (f'<p class="note">🎰 <b>Jackpott {kr(an["jackpott"])}</b> – potten blir ca '
                   f'{(an.get("jp_faktor", 1) - 1) * 100:.0f} % större, så kravet på värdeindex sänks.</p>')
    elif config.SYSTEM_BARA_JACKPOTT:
        status += '<p class="note">Ingen jackpott – boten pappersspelar inte den här omgången, bara visar.</p>' 
    bra = sy["vardeindex"] >= an["kravs"]
    return (f'<div class="card"><div class="card-head"><h3>{escape(an["typ"])} · {escape(an["bana"])}</h3>'
            f'<span class="time">{tid}</span></div>{status}'
            f'<p class="plain" style="margin-top:6px">Botens förslag: <b>{sy["rader"]:.0f} rader för {kr(sy["kostnad"])}</b>. '
            f'Siffrorna är startnummer, en grupp per avdelning:</p>'
            f'<div class="sys">{escape(sy["val"].replace("/", " / "))}</div>'
            f'<p class="note">Värdeindex <b class="{"up" if bra else "down"}">{sy["vardeindex"]:.2f}</b> '
            f'(behövs ~{an["kravs"]:.2f}) · chans alla rätt {sy["traffchans"]*100:.2f} %. '
            + ("Systemet är <b>bättre</b> än vanliga spelares – värt att spela." if bra else
               "Systemet är <b>inte tillräckligt</b> mycket bättre än vanliga spelares.") + '</p>'
            + vad("Vad är värdeindex?", "Hur mycket bättre botens system är än en vanlig spelares. 1,0 = lika bra. ATG behåller "
                  "35 % av potten, så det behövs runt 1,5 för att gå plus i längden.")
            + ''
            f'<p class="note" style="margin-top:10px">Grön stapel = botens chans. Gult streck = hur många som spelat hästen. '
            f'Går den gröna stapeln förbi det gula strecket är hästen <b>understreckad</b> – där finns värdet.</p>'
            + _varde_html(an) +
            f'{avd}<div class="legend"><span><i></i>Botens chans</span><span><u></u>Streck (vad folket tror)</span></div></div>')



# ---------------- Förklaringar i klartext ----------------
# (text när hästen har HÖGRE värde än fältet, text när den har LÄGRE)
FRASER = {
    "auto": ("autostart", "voltstart"), "spar_inner": ("bra innerspår", "inte innerspår"),
    "spar_ytter": ("ytterspår", "inte ytterspår"), "andra_led": ("startar i andra ledet", "startar i första ledet"),
    "volt_spar_dalig": ("dåligt voltspår", "bra voltspår"), "tillagg_20m": ("har tillägg", "inget tillägg"),
    "alder": ("äldre än fältet", "yngre än fältet"), "ar_3": ("3-åring", "äldre häst"),
    "hingst": ("hingst", "ej hingst"), "sto": ("sto", "ej sto"),
    "log_intjanat": ("har tjänat mycket", "har tjänat lite"), "log_starter": ("många starter", "få starter"),
    "seger_pct": ("vinner ofta", "vinner sällan"), "topp3_pct": ("ofta topp 3", "sällan topp 3"),
    "log_per_start": ("mycket pengar per start", "lite pengar per start"),
    "ar_seger_pct": ("vunnit mycket i år", "vunnit lite i år"), "ar_starter_log": ("många starter i år", "få starter i år"),
    "ar_form_saknas": ("inte startat i år", "startat i år"), "rekord_km": ("långsamt rekord", "snabbt rekord"),
    "rekord_saknas": ("saknar rekord", "har rekord"), "rekord_rel": ("sämre rekord än fältet", "bättre rekord än fältet"),
    "kusk_seger_pct": ("toppkusk", "svagare kusk"), "kusk_starter_log": ("rutinerad kusk", "ovan kusk"),
    "tranare_seger_pct": ("formstark tränare", "svagare tränare"),
    "barfota_fram": ("barfota fram", "skor fram"), "barfota_bak": ("barfota bak", "skor bak"),
    "skobyte": ("skobyte", "samma skor"), "amerikansk_vagn": ("amerikansk vagn", "vanlig vagn"),
    "log_snittodds5": ("höga odds senaste", "låga odds senaste"), "snittodds_saknas": ("ny häst, få lopp", "har startat förut"),
    "startpoang": ("många startpoäng", "få startpoäng"), "lang_distans": ("lång distans", "inte lång distans"),
    "kort_distans": ("kort distans", "inte kort distans"),
    "log_dagar_vila": ("lång vila", "startade nyss"), "lang_vila": ("vilat över 2 mån", "inte långvilad"),
    "vila_saknas": ("ingen formdata", "har formdata"), "galopp_senaste": ("galopp senast", "felfri senast"),
    "galopp_andel5": ("galopperar ofta", "galopperar sällan"), "disk_senaste": ("diskad senast", "ej diskad senast"),
    "form5": ("bra form", "svag form"), "seger_senaste": ("vann senast", "vann inte senast"),
    "km5_rel": ("långsammare tider senaste", "snabba tider senaste"),
    "log_odds_senaste": ("höga odds senast", "låga odds senast"), "forsta_barfota": ("barfota för första gången", "ej barfotabyte"),
    "kuskbyte": ("bytt kusk", "samma kusk"), "kuskbyte_topp": ("bytt till toppkusk", "ej bytt till toppkusk"),
    "tung_bana": ("tung bana", "lätt bana"), "vinterbana": ("vinterbana", "ej vinterbana"),
    "hemmabana": ("hemmabana", "bortabana"), "rorelse": ("spelas ner just nu", "spelas upp just nu"),
    "ai_poang": ("bra AI-betyg", "svagt AI-betyg"),
}


def _skal_html(skal):
    ut = []
    for item in skal or []:
        f, bidrag, riktning = (list(item) + [1])[:3]
        hog, lag = FRASER.get(f, (ETIKETT.get(f, f), ETIKETT.get(f, f)))
        text = hog if riktning > 0 else lag
        ut.append(f'<span class="{"plus" if bidrag > 0 else "minus"}">{"✓" if bidrag > 0 else "✗"} {escape(text)}</span>')
    return f'<div class="skal">{"".join(ut)}</div>' if ut else ""


# ---------------- Grafer (SVG, ritade i Python) ----------------
W, H = 380, 190
PL, PR, PT, PB = 44, 10, 12, 26


def _snygga(lo, hi, steg=4):
    """Runda axeln till jämna steg (1, 2, 2,5 eller 5 gånger tiopotens)."""
    rå = (hi - lo) / steg or 1
    pot = 10 ** math.floor(math.log10(abs(rå)))
    d = next(m * pot for m in (1, 2, 2.5, 5, 10) if m * pot >= rå)
    return math.floor(lo / d) * d, math.ceil(hi / d) * d, d


def _axlar(lo, hi, steg=4, fmt=lambda v: f"{v:.0f}"):
    ut = ""
    d = (hi - lo) / steg
    for i in range(steg + 1):
        v = lo + d * i
        y = PT + (hi - v) * (H - PT - PB) / (hi - lo)
        ut += (f'<line x1="{PL}" x2="{W-PR}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--line)"/>'
               f'<text x="{PL-6}" y="{y+4:.1f}" text-anchor="end">{fmt(v)}</text>')
    return ut


def _x(i, n):
    return PL + (i + 0.5) * (W - PL - PR) / max(n, 1)


def _y(v, lo, hi):
    return PT + (hi - v) * (H - PT - PB) / (hi - lo)


def figur(titel, forklaring, svg, tabell=""):
    return (f'<div class="figur"><h3>{titel}</h3><p class="note">{forklaring}</p>{svg}'
            + (f'<details><summary>Visa som tabell</summary>{tabell}</details>' if tabell else "") + '</div>')


def linjediagram(etiketter, serier, fmt=lambda v: f"{v:.0f}", nollinje=None):
    """serier: [(namn, värden, färgvariabel, streckad)] – en y-axel, direkta etiketter."""
    alla = [v for _, vs, _, _ in serier for v in vs if v is not None] + ([nollinje] if nollinje is not None else [])
    lo, hi = min(alla), max(alla)
    lo, hi, d = _snygga(lo, hi)
    if hi == lo:
        hi = lo + d
    n = len(etiketter)
    svg = f'<svg viewBox="0 0 {W} {H}" role="img">{_axlar(lo, hi, steg=round((hi - lo) / d), fmt=fmt)}'
    if nollinje is not None:
        y = _y(nollinje, lo, hi)
        svg += f'<line x1="{PL}" x2="{W-PR}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--soft)" stroke-dasharray="3 5"/>'
    steg = max(1, n // 4)
    for i, e in enumerate(etiketter):
        if i % steg == 0 or i == n - 1:
            svg += f'<text x="{_x(i, n):.1f}" y="{H-8}" text-anchor="middle">{escape(str(e))}</text>'
    for namn, vs, farg, streckad in serier:
        pts = [(_x(i, n), _y(v, lo, hi), v, etiketter[i]) for i, v in enumerate(vs) if v is not None]
        if not pts:
            continue
        svg += (f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)}" fill="none" stroke="var({farg})" '
                f'stroke-width="2" stroke-linejoin="round"{" stroke-dasharray=\"6 4\"" if streckad else ""}/>')
        for x, y, v, e in pts:
            svg += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="var({farg})" stroke="var(--paper)" stroke-width="2">'
                    f'<title>{escape(str(e))}: {namn} {fmt(v)}</title></circle>')
        x, y, v, _ = pts[-1]
        svg += f'<text class="lbl" x="{min(x + 6, W - 4):.1f}" y="{y - 8:.1f}" text-anchor="end">{escape(namn)}</text>'
    return svg + "</svg>"


def stapeldiagram(etiketter, varden, fmt=lambda v: f"{v:+.0f}"):
    """En stapel per etikett, grön över noll och röd under (plus +/− i tooltip)."""
    lo, hi = min(min(varden), 0), max(max(varden), 0)
    lo, hi, d = _snygga(lo, hi)
    if hi == lo:
        hi = lo + d
    n = len(varden)
    bredd = max(4, (W - PL - PR) / n - 4)
    svg = f'<svg viewBox="0 0 {W} {H}" role="img">{_axlar(lo, hi, steg=round((hi - lo) / d), fmt=fmt)}'
    y0 = _y(0, lo, hi)
    steg = max(1, n // 5)
    for i, (e, v) in enumerate(zip(etiketter, varden)):
        x = _x(i, n) - bredd / 2
        y = _y(v, lo, hi)
        farg = "var(--up)" if v >= 0 else "var(--down)"
        svg += (f'<rect x="{x:.1f}" y="{min(y, y0):.1f}" width="{bredd:.1f}" height="{max(abs(y0 - y), 1):.1f}" rx="3" '
                f'fill="{farg}"><title>{escape(str(e))}: {fmt(v)}</title></rect>')
        if i % steg == 0 or i == n - 1:
            svg += f'<text x="{_x(i, n):.1f}" y="{H-8}" text-anchor="middle">{escape(str(e))}</text>'
    return svg + f'<line x1="{PL}" x2="{W-PR}" y1="{y0:.1f}" y2="{y0:.1f}" stroke="var(--soft)"/></svg>'


def kalibrering(punkter):
    """punkter: [(förutsagd, faktisk, antal)]. Prickar nära diagonalen = boten är ärlig om sina chanser."""
    hi = max([0.1] + [max(p, f) for p, f, _ in punkter]) * 1.1
    w = W
    svg = f'<svg viewBox="0 0 {w} {H}" role="img">{_axlar(0, hi * 100, fmt=lambda v: f"{v:.0f} %")}'
    x = lambda v: PL + v / hi * (w - PL - PR)
    y = lambda v: _y(v * 100, 0, hi * 100)
    svg += (f'<line x1="{x(0):.1f}" y1="{y(0):.1f}" x2="{x(hi):.1f}" y2="{y(hi):.1f}" stroke="var(--soft)" stroke-dasharray="4 5"/>'
            f'<text x="{x(hi*0.6):.1f}" y="{y(hi*0.6)-8:.1f}" text-anchor="end">perfekt</text>')
    for i in range(5):
        v = hi * i / 4
        svg += f'<text x="{x(v):.1f}" y="{H-8}" text-anchor="middle">{v*100:.0f} %</text>'
    for p, f, n in punkter:
        svg += (f'<circle cx="{x(p):.1f}" cy="{y(f):.1f}" r="{4 + min(n, 400) ** 0.5 / 4:.1f}" fill="var(--s1)" '
                f'stroke="var(--paper)" stroke-width="2" opacity=".85"><title>Boten sa {p*100:.0f} % – det blev '
                f'{f*100:.0f} % ({n} hästar)</title></circle>')
    return svg + "</svg>"


# ---------------- Sidskal ----------------
SIDOR = [("index.html", "🏠", "Översikt"), ("kupong.html", "🎟️", "Kupong"), ("lopp.html", "🏇", "Lopp"), ("vecka.html", "📅", "Veckan"),
         ("hastar.html", "🐴", "Hästar"), ("arena.html", "🏁", "Arenan"), ("utveckling.html", "📈", "Facit"),
         ("hjalp.html", "❓", "Hjälp")]


def skal(titel, aktiv, uppdaterad, innehall, uppdatera=True):
    meny = "".join(f'<a href="{f}" class="{"aktiv" if f == aktiv else ""}"><span>{i}</span>{n}</a>' for f, i, n in SIDOR)
    return f"""<!DOCTYPE html>
<html lang="sv"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(titel)} · ATG-boten</title>
{'<meta http-equiv="refresh" content="300">' if uppdatera else ''}
<link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="ikon.png"><link rel="icon" href="ikon.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="theme-color" content="#16261d">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;700&family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<div class="top"><div class="top-in"><span class="brand">{escape(titel)}</span><small>Uppdaterad {escape(uppdaterad)}</small></div></div>
<main>{innehall}</main>
<nav class="bottom"><div>{meny}</div></nav>
</body></html>"""


# ---------------- Sida: Kupong (hjälper dig lägga spelen själv) ----------------
LAGE_TEXT = {
    "ova": ("ova", "🎓 Övningsläge PÅ – notiserna märks ÖVNING. Lägg inga riktiga spel."),
    "skarp": ("skarp", "💰 Övningsläge AV – notiserna är skarpa. Spela bara för pengar du har råd att förlora."),
    "av": ("av", "⏸ Kupongen är avstängd – inga förslag eller SPELA NU skickas."),
}


def _lage_html(lage, redo):
    klass, text = LAGE_TEXT.get(lage, LAGE_TEXT["ova"])
    return (f'<section id="lage" data-lage="{lage}" data-redo="{1 if redo else 0}"><h2>Övningsläge</h2>'
            '<div class="vaxel"><span><b>Övningsläge</b><small>På = öva utan riktiga pengar</small></span>'
            f'<button class="brytare" id="b-ova" role="switch" aria-checked="{"true" if lage != "skarp" else "false"}" '
            'aria-label="Övningsläge"></button></div>'
            '<div class="vaxel"><span><b>Kupong-notiser</b><small>Av = boten skickar inga förslag alls</small></span>'
            f'<button class="brytare gron" id="b-notis" role="switch" aria-checked="{"false" if lage == "av" else "true"}" '
            'aria-label="Kupong-notiser"></button></div>'
            f'<p class="lagebanner {klass}" id="lage-text">{text}</p>'
            '<div id="lage-bekrafta" hidden></div><p class="note" id="lage-kvitto"></p>'
            + vad("Hur fungerar knapparna?", "Appen skickar ditt val till boten via samma notis-kanal som Godkänn och Lagt. "
                  "Boten byter läge inom en minut när den vaktar, annars när nästa vaktpass startar, och skickar en notis "
                  "när bytet är klart. Första gången behöver du ha öppnat en kupong från en notis (Visa kupong), "
                  "så att appen vet vart den ska skicka.")
            + '</section>')


LAGE_JS = r"""
(function(){
  var sek = document.getElementById('lage'); if(!sek) return;
  var riktig = sek.getAttribute('data-lage'), redo = sek.getAttribute('data-redo') === '1';
  var bOva = document.getElementById('b-ova'), bNotis = document.getElementById('b-notis');
  var txt = document.getElementById('lage-text'), kv = document.getElementById('lage-kvitto'),
      bek = document.getElementById('lage-bekrafta');
  var TEXT = {ova: ['ova', '🎓 Övningsläge PÅ – notiserna märks ÖVNING. Lägg inga riktiga spel.'],
              skarp: ['skarp', '💰 Övningsläge AV – notiserna är skarpa. Spela bara för pengar du har råd att förlora.'],
              av: ['av', '⏸ Kupongen är avstängd – inga förslag eller SPELA NU skickas.']};
  function ls(k, v){ try { if (v === undefined) return localStorage.getItem(k);
    if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch(e) { return null; } }
  function visa(l, vantar){
    bOva.setAttribute('aria-checked', l !== 'skarp' ? 'true' : 'false');
    bNotis.setAttribute('aria-checked', l !== 'av' ? 'true' : 'false');
    txt.className = 'lagebanner ' + TEXT[l][0]; txt.textContent = TEXT[l][1];
    kv.textContent = vantar ? '⏳ Skickat kl ' + vantar + '. Boten byter läge inom en minut när den vaktar (annars vid nästa vaktpass) och skickar en notis.' : '';
  }
  var v = null; try { v = JSON.parse(ls('atg_lage_vantar') || 'null'); } catch(e) {}
  if (v && (v.lage === riktig || Date.now() - v.t > 12 * 3600 * 1000)) { ls('atg_lage_vantar', null); v = null; }
  visa(v ? v.lage : riktig, v ? v.kl : '');
  function skicka(l){
    bek.hidden = true;
    var amne = ls('atg_svar');
    if (!amne) { kv.textContent = 'Appen är inte ihopkopplad med boten än. Tryck "Visa kupong" i en kupong-notis en gång, sedan fungerar knapparna.'; return; }
    kv.textContent = 'Skickar …';
    fetch('https://ntfy.sh/' + encodeURIComponent(amne), {method: 'POST', body: 'lage ' + l}).then(function(){
      var kl = new Date().toTimeString().slice(0, 5);
      ls('atg_lage_vantar', JSON.stringify({lage: l, t: Date.now(), kl: kl}));
      visa(l, kl);
    }, function(){ kv.textContent = 'Kunde inte skicka – kolla nätet och försök igen.'; });
  }
  function nu(){ return bNotis.getAttribute('aria-checked') !== 'true' ? 'av' : (bOva.getAttribute('aria-checked') === 'true' ? 'ova' : 'skarp'); }
  bOva.onclick = function(){
    if (nu() === 'av') { kv.textContent = 'Kupong-notiserna är avstängda. Slå på dem först.'; return; }
    if (bOva.getAttribute('aria-checked') !== 'true') { skicka('ova'); return; }
    bek.hidden = false;
    bek.innerHTML = '<div class="bekrafta"><b>Stänga av övningsläget?</b><p class="note" style="margin:6px 0 0">' +
      (redo ? 'Mätaren är grön, men spela ändå bara för pengar du har råd att förlora.'
            : '🔴 Mätaren är inte grön än – kupongspelen har inte gått plus över tillräckligt många spel. Boten rekommenderar att du fortsätter öva.') +
      '</p><button class="ja" id="lj">Ja, stäng av övningsläget</button><button class="nej" id="ln">Avbryt</button></div>';
    document.getElementById('lj').onclick = function(){ skicka('skarp'); };
    document.getElementById('ln').onclick = function(){ bek.hidden = true; };
  };
  bNotis.onclick = function(){
    skicka(bNotis.getAttribute('aria-checked') === 'true' ? 'av' : 'ova');
  };
})();
"""
KUPONG_JS = r"""
(function(){
  var h = location.hash.slice(1); if(!h) return;
  var d; try { d = JSON.parse(decodeURIComponent(h)); } catch(e) { return; }
  var box = document.getElementById('live'); if(!box || !d.rader) return;
  try { if (d.svar) localStorage.setItem('atg_svar', d.svar); else d.svar = localStorage.getItem('atg_svar'); } catch(e) {}
  function esc(t){ return String(t==null?'':t).replace(/[&<>"]/g, function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];}); }
  var start = new Date(d.start);
  var slut = d.steg !== 'forhand';
  var klass = d.rader.length ? (slut ? 'spela' : 'forhand') : 'stryk';
  var rubrik = !d.rader.length ? 'STRYK – lägg inget spel' : (slut ? 'SPELA NU' : 'Förslag – godkänn?');
  var text = d.rader.map(function(r){
    return r.form + ' ' + r.val + (r.hast ? ' ' + r.hast : '') + ' – ' + r.insats + ' kr';
  }).join('\n');
  var html = (d.ova ? '<span class="ova">ÖVNING – lägg inget riktigt spel</span>' : '') +
    '<p class="banner ' + klass + '-t">' + rubrik + '</p>' +
    '<p class="kicker">' + esc(d.bana) + ' lopp ' + esc(d.nr) + ' · start kl ' + esc(d.start.slice(11,16)) + '</p>' +
    '<p class="ned" id="ned">–:–</p><p class="note">kvar till start</p>';
  d.rader.forEach(function(r){
    html += '<div class="krad"><span class="f">' + esc(r.form) + ' ' + esc(r.val) + '</span><span class="i">' + esc(r.insats) + ' kr</span>' +
      '<span class="h">' + esc(r.hast) + '</span><span class="o">odds nu ' + Number(r.odds).toFixed(2) +
      (r.lagsta_odds ? '<br>spela inte under ' + Number(r.lagsta_odds).toFixed(2) : '') + '</span></div>';
  });
  if (d.rader.length) html += '<p class="note">Summa: <b>' + d.rader.reduce(function(a,r){return a + r.insats;}, 0) + ' kr</b></p>';
  html += '<div class="knappar">';
  if (d.rader.length) html += '<button id="kopiera">📋 Kopiera</button>';
  html += '<a class="atg' + (d.rader.length ? '' : ' hel') + '" href="' + esc(d.atg) + '">Öppna ATG →</a>';
  if (d.svar && !slut && d.rader.length) html += '<button class="ja" data-s="ok">✓ Godkänn</button><button class="nej" data-s="nej">✗ Nej</button>';
  if (d.svar && slut && d.rader.length) html += '<button class="ja hel" data-s="lagt">✓ Jag har lagt spelet</button>';
  html += '</div><p class="note" id="kvitto"></p>';
  box.className = 'kup ' + klass; box.innerHTML = html; box.hidden = false;
  function tick(){
    var s = Math.round((start - new Date())/1000), el = document.getElementById('ned');
    if (s <= 0) { el.textContent = 'Startat'; return; }
    el.textContent = s >= 3600 ? Math.floor(s/3600) + ' h ' + Math.floor(s%3600/60) + ' min'
                               : Math.floor(s/60) + ':' + ('0' + (s%60)).slice(-2);
  }
  tick(); setInterval(tick, 1000);
  var k = document.getElementById('kopiera');
  if (k) k.onclick = function(){
    var t = d.bana + ' lopp ' + d.nr + '\n' + text;
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(
      function(){ k.textContent = '✓ Kopierat'; }, function(){ k.textContent = 'Gick inte att kopiera'; });
  };
  Array.prototype.forEach.call(box.querySelectorAll('button[data-s]'), function(b){
    b.onclick = function(){
      var ord = b.getAttribute('data-s');
      fetch('https://ntfy.sh/' + encodeURIComponent(d.svar), {method: 'POST', body: ord + ' ' + d.id}).then(function(){
        document.getElementById('kvitto').textContent = {ok: '✓ Godkänt – SPELA NU kommer 3 min före start.',
          nej: '✗ Nej – boten hoppar över det här loppet.', lagt: '✓ Antecknat som lagt. Lycka till!'}[ord];
      }, function(){ document.getElementById('kvitto').textContent = 'Kunde inte skicka – kolla nätet och försök igen.'; });
    };
  });
})();
"""


def sida_kupong(df, kup, nu, uppdaterad):
    import kupong as _k
    lage = (kup or {}).get("lage")
    _k._LAGE = lage if lage in _k.LAGEN else None
    lage = _k.aktuellt_lage()
    html = '<div id="live" hidden></div>@@LAGE@@<section><h2>Snabbkupongen</h2>'
    html += (f'<ol class="steg"><li><b>~{config.FORSLAG_FORE_MIN} min före start:</b> förslag i mobilen. Tryck '
             '<b>Godkänn</b> eller <b>Nej</b> direkt i notisen.</li>'
             f'<li><b>{config.SPELA_FORE_MIN} min före start:</b> <b>SPELA NU</b> (larmar) eller <b>STRYK</b>. Hela '
             'kupongen står i notisen – tryck för att se den stort.</li>'
             '<li>Lägg spelet i ATG-appen och tryck <b>Lagt ✓</b>.</li></ol>'
             '<p class="note">Boten lägger aldrig riktiga spel själv. Hinner du inte räknas det bara som pappersspel.</p>')
    html += vad("Vad betyder \"spela inte under\"?", "Lägsta oddset där spelet fortfarande är värt det enligt boten. "
                "Har oddset hunnit sjunka under den siffran när du ska lägga spelet: hoppa över det.")
    html += '</section>'

    # Redo för riktiga spel? Räknas bara på spelformerna som hamnar på kupongen.
    rattade = df[df.status.isin(["vunnen", "förlorad"])] if not df.empty else df
    if len(rattade):
        rattade = rattade[rattade.typ.astype(str).str.replace("-pool", "").isin(config.KUPONG_SPELFORMER)]
    n = len(rattade)
    ins = float(rattade.insats.sum()) if n else 0.0
    ut = float(rattade.utbetalning.sum()) if n else 0.0
    roi = (ut - ins) / ins if ins else 0.0
    storsta = float(rattade.utbetalning.max()) if n else 0.0
    roi_utan = (ut - storsta - ins) / ins if ins else 0.0
    mal = 300
    redo = n >= mal and roi > 0 and roi_utan > 0
    html += ('<section><h2>Redo för riktiga spel?</h2>'
             f'<p class="note">Räknat på {", ".join(config.KUPONG_SPELFORMER)} – spelen som hamnar på kupongen.</p>'
             f'<p class="plain">Avgjorda spel: <b>{n} av {mal}</b></p>'
             f'<div class="matare"><i style="width:{min(n / mal, 1) * 100:.0f}%"></i></div>'
             f'<p class="plain">Avkastning: <b class="{"up" if roi > 0 else "down"}">{roi*100:+.1f} %</b> · '
             f'utan största vinsten: <b class="{"up" if roi_utan > 0 else "down"}">{roi_utan*100:+.1f} %</b></p>')
    if redo:
        html += '<p class="plain">🟢 <b>Kupongspelen har gått plus över tillräckligt många spel</b>, även utan turträffen. Du kan överväga skarpt läge.</p>'
    elif roi <= 0 or roi_utan <= 0:
        html += '<p class="plain">🔴 <b>Inte än.</b> Kupongspelen går minus (eller bara plus tack vare en enda stor träff). Fortsätt öva.</p>'
    else:
        html += f'<p class="plain">🟡 <b>Inte än.</b> {mal - n} spel kvar innan resultatet säger något.</p>'
    html = html.replace("@@LAGE@@", _lage_html(lage, redo))
    html += vad("Varför 300 spel och \"utan största vinsten\"?", "Med få spel kan vinst eller förlust bero på ren tur. "
                "Och om en enda stor träff står för hela vinsten är det också tur. Grönt kräver båda: många spel och plus "
                "även när den största vinsten räknas bort.")
    html += '</section>'

    # Veckan och dagens kuponger
    vecka = "%d-%02d" % nu.isocalendar()[:2]
    lopp = (kup or {}).get("lopp", {})
    anv = sum(r["insats"] for p in lopp.values() if _k._vecka(p.get("start")) == vecka
              and p.get("beslut") == "spela" and p.get("svar") in ("ok", "lagt") for r in p.get("slut", []))
    html += ('<section><h2>Den här veckan</h2>'
             f'<p class="plain">Godkända spel: <b>{kr(anv)}</b> av veckobudgeten {kr(config.KUPONG_VECKOBUDGET)}</p>'
             f'<div class="matare"><i style="width:{min(anv / max(config.KUPONG_VECKOBUDGET, 1), 1) * 100:.0f}%;'
             f'background:{"var(--down)" if anv >= config.KUPONG_VECKOBUDGET else "var(--acc)"}"></i></div>'
             f'<p class="note">Max {kr(config.KUPONG_MAX_INSATS)} per spel. Ändra i config.py.</p></section>')
    idag = nu.date().isoformat()
    dagens = sorted(((k, p) for k, p in lopp.items() if str(p.get("start", ""))[:10] == idag),
                    key=lambda kp: kp[1]["start"])
    html += '<section><h2>Dagens kuponger</h2>'
    if not dagens:
        html += '<p class="empty">Inga förslag än idag. De kommer när boten hittar starka spel.</p>'
    # Resultatet för varje kupongrad (samma spel finns som pappersspel)
    facit = {}
    if not df.empty:
        for _, r in df.iterrows():
            facit[(str(r.lopp_id), str(r.typ).replace("-pool", ""), str(r.val))] = (float(r.insats), r.status, float(r.utbetalning or 0))
    dag_spela, dag_lagt = [], []
    rad_html = {}
    for lid, p in dagens:
        rr = p.get("slut") or p.get("forhand") or []
        delar = []
        for r in rr:
            f = facit.get((lid, r["form"], str(r["val"])))
            if not f:
                delar.append(f'<div class="bet">{escape(_k.rad_text(r))}</div>')
                continue
            klass, etikett, belopp, _d = _resultat(f[0], f[1], f[2], kronor=r["insats"])
            if p.get("beslut") == "spela" and f[1] in ("vunnen", "förlorad"):
                v = (f[2] / f[0] * r["insats"] if f[0] else 0) - r["insats"]
                dag_spela.append(v)
                if p.get("svar") == "lagt":
                    dag_lagt.append(v)
            if klass == "vantar":
                res = '⏳ Väntar på resultat'
            else:
                om = "" if p.get("beslut") == "spela" else "Hade gett: "
                res = (f'{"✅" if klass == "vann" else "❌"} {om}{etikett} {belopp}'
                       + (" (du lade spelet)" if p.get("svar") == "lagt" and p.get("beslut") == "spela" else ""))
            delar.append(f'<div class="bet {klass}">{escape(_k.rad_text(r))}'
                         f'<span class="res {"up" if klass == "vann" else "down" if klass == "forlust" else ""}">{res}</span></div>')
        rad_html[lid] = "".join(delar)
    if dag_spela:
        n_spela = sum(dag_spela)
        html += (f'<div class="netto-dag {"vann" if n_spela >= 0 else "forlust"}"><span>Om du spelat alla SPELA idag '
                 f'({len(dag_spela)} spel)</span><b class="{"up" if n_spela >= 0 else "down"}">{krt(n_spela)}</b></div>')
    if dag_lagt:
        n_lagt = sum(dag_lagt)
        html += (f'<div class="netto-dag {"vann" if n_lagt >= 0 else "forlust"}"><span>Spelen du lade idag '
                 f'({len(dag_lagt)} st)</span><b class="{"up" if n_lagt >= 0 else "down"}">{krt(n_lagt)}</b></div>')
    beslut_text = {"spela": ("SPELA", "vunnen"), "stryk": ("STRUKET", "förlorad"), "nej": ("NEJ", ""),
                   "budget": ("BUDGET NÅDD", "förlorad"), None: ("väntar", "öppen")}
    svar_text = {"ok": "du godkände", "nej": "du sa nej", "lagt": "du lade spelet ✓", None: "inget svar"}
    for lid, p in dagens:
        bt, bk = beslut_text.get(p.get("beslut"), (p.get("beslut"), ""))
        rr = p.get("slut") or p.get("forhand") or []
        html += (f'<div class="card"><div class="card-head"><h3>{escape(p["bana"])} lopp {p["nr"]}</h3>'
                 f'<span class="time">{p["start"][11:16]}</span></div>'
                 f'<p class="note"><span class="chip {bk}">{bt}</span> · {svar_text.get(p.get("svar"), "")}</p>')
        html += rad_html.get(lid, "")
        if rr and p.get("beslut") != "stryk":
            steg = "slut" if p.get("slut") else "forhand"
            html += f'<a class="knapp" href="{escape(_k.kupong_lank(lid, p, steg, med_svar=False))}">Visa kupongen</a>'
        html += '</div>'
    html += '</section>'
    return skal("Kupong", "kupong.html", uppdaterad, html + f"<script>{KUPONG_JS}</script><script>{LAGE_JS}</script>")


# ---------------- Sida: Lopp (dagens program) ----------------
def _starter_html(h, lopp_klart):
    info = [f'<b>{escape(h["kusk"])}</b>' + (f' · tr. {escape(h["tranare"])}' if h.get("tranare") else "")]
    rad2 = [f'{escape(h.get("kon",""))} {h.get("alder","")} år', f'spår {h["spar"]}' + (f' · {h["avstand"]} m' if h.get("avstand") else "")]
    if h.get("rekord"):
        rad2.append(f'rek {escape(h["rekord"])}')
    info.append(" · ".join(rad2))
    rad3 = []
    if h.get("form"):
        rad3.append(f'form <b>{escape(h["form"])}</b>')
    if h.get("vila") is not None:
        rad3.append(f'{h["vila"]:.0f} d vila')
    if h.get("starter"):
        rad3.append(f'{h["starter"]} st {h.get("seg","")}')
    if h.get("intjanat"):
        rad3.append(kr(h["intjanat"]))
    if h.get("skor"):
        rad3.append(escape(h["skor"]))
    info.append(" · ".join(rad3))
    taggar = ""
    if h.get("rorelse") is not None and abs(h["rorelse"]) >= 0.1:
        taggar += ' <span class="tag up">▲ spelas ner</span>' if h["rorelse"] > 0 else ' <span class="tag down">▼ spelas upp</span>'
    if h.get("ai"):
        taggar += f' <span class="tag">AI {h["ai"]:+.0f}</span>'
    if h.get("varde") is not None and h["varde"] >= config.MIN_OVERVARDE and h["p"] >= config.MIN_SANNOLIKHET:
        taggar += f' <span class="tag up">värde {h["varde"]*100:+.0f} %</span>'
    plac = ""
    if lopp_klart and h.get("placering"):
        plac = f' <span class="chip {"vunnen" if h["placering"] == 1 else ""}">{h["placering"]:.0f}:a</span>'
    odds = f'<b>{h["odds"]:.2f}</b>' if h.get("odds") else "<b>–</b>"
    skala = 0.6
    return (f'<div class="starter{" vinst" if lopp_klart and h.get("placering") == 1 else ""}"><div class="srad">'
            f'<span class="nr">{h["nr"]}</span><div><b>{escape(h["hast"])}</b>{plac}{taggar}'
            f'<div class="sinfo">{"<br>".join(info)}</div>'
            f'<div class="bar" style="margin-top:7px"><i style="width:{min(h["p"]/skala,1)*100:.1f}%"></i>'
            f'<u style="left:{min(h.get("pm",0)/skala,1)*100:.1f}%"></u></div></div>'
            f'<div class="odds">{odds}odds<br><span style="color:var(--acc);font-weight:700">{h["p"]*100:.0f} %</span> boten</div>'
            f'</div>{_skal_html(h.get("skal"))}</div>')


def _tankar(pr):
    fav = next(h for h in pr["hastar"] if h["nr"] == pr["favorit"])
    mfav = next(h for h in pr["hastar"] if h["nr"] == pr["marknadsfavorit"])
    steg = [f'<b>Boten</b> tror mest på <b>{fav["nr"]} {escape(fav["hast"])}</b>: {fav["p"]*100:.0f} % chans att vinna.']
    if fav["nr"] != mfav["nr"]:
        steg.append(f'<b>Oddsen</b> (alla andra spelare) tror i stället mest på {mfav["nr"]} {escape(mfav["hast"])} '
                    f'({mfav["pm"]*100:.0f} %). Här tycker boten och folket olika.')
    else:
        steg.append(f'<b>Oddsen</b> (alla andra spelare) håller med: {fav["pm"]*100:.0f} %.')
    varde = [h for h in pr["hastar"] if h["nr"] in pr.get("varde", [])]
    if varde:
        steg.append("<b>Beslut:</b> " + ", ".join(
            f'{h["nr"]} {escape(h["hast"])} har för högt odds ({h["odds"]:.1f}). Boten tror på {h["p"]*100:.0f} %, '
            f'oddset bara {100 / h["odds"]:.0f} %' for h in varde) + " – därför finns ett värdespel.")
    else:
        steg.append("<b>Beslut:</b> inget spel. Oddsen stämmer ungefär med botens chanser, så det lönar sig inte.")
    return '<ol class="steg">' + "".join(f"<li>{s}</li>" for s in steg) + "</ol>"


def _vader_text(v):
    """' · 🌡 −3 °C · 🌧 2 mm · 💨 5 m/s' från SMHI (tomt om vädret saknas)."""
    if not v or v.get("temp") is None:
        return ""
    t = f' · {"❄️" if v["temp"] < 0 else "🌡"} {v["temp"]:.0f} °C'.replace("-", "−")
    if v.get("regn24"):
        t += f' · 🌧 {v["regn24"]:.0f} mm'
    if v.get("vind") is not None and v["vind"] >= 6:
        t += f' · 💨 {v["vind"]:.0f} m/s'
    return t


def sida_lopp(program, uppdaterad):
    lopp = sorted((program or {}).get("lopp", {}).values(), key=lambda p: str(p["start"]))
    if not lopp:
        return skal("Dagens lopp", "lopp.html", uppdaterad, '<section><h2>Dagens lopp</h2><p class="empty">Programmet '
                    'fylls i när boten startar sitt första vaktpass för dagen (09:40).</p></section>')
    html = ('<section><h2>Dagens lopp</h2><p class="note">Alla svenska travlopp idag, som i programmet hos ett ombud. '
            'Tryck på ett lopp för startlistan. <b>Grön stapel</b> = botens chans, <b>gult streck</b> = vad oddsen säger. '
            '✓ och ✗ visar vad som drar upp eller ner just den hästen jämfört med de andra.</p>')
    for bana in dict.fromkeys(p["bana"] for p in lopp):
        html += f'<p class="dag">{escape(bana)}</p>'
        for pr in [p for p in lopp if p["bana"] == bana]:
            klart = pr.get("status") == "results"
            vinn = next((h for h in pr["hastar"] if h.get("placering") == 1), None)
            fav = next(h for h in pr["hastar"] if h["nr"] == pr["favorit"])
            if klart and vinn:
                rank = sorted(pr["hastar"], key=lambda h: -h["p"]).index(vinn) + 1
                rad = (f'Vann: <b>{vinn["nr"]} {escape(vinn["hast"])}</b> – '
                       + ("✅ botens favorit" if rank == 1 else f"botens {rank}:a val"))
            else:
                rad = f'Tror på <b>{fav["nr"]} {escape(fav["hast"])}</b> ({fav["p"]*100:.0f} %)'
                if pr.get("varde"):
                    rad += ' · <span class="tag up">värdespel finns</span>'
            html += (f'<details class="race"><summary><div class="rhead"><h3>Lopp {pr["nr"]}</h3>'
                     f'<span class="time">{str(pr["start"])[11:16]}</span></div>'
                     f'<p class="note" style="margin:2px 0 0">{pr["distans"]} m {pr["startmetod"]} · {pr["antal"]} hästar{_vader_text(pr.get("vader"))}</p>'
                     f'<p class="plain" style="margin-top:4px">{rad}</p></summary><div class="rbody">'
                     f'<p class="note" style="margin-top:10px">{escape(pr.get("namn",""))}</p>'
                     f'<p class="plain">💭 <b>Så tänker boten om loppet</b></p>{_tankar(pr)}'
                     + "".join(_starter_html(h, klart) for h in sorted(pr["hastar"], key=lambda h: h["nr"]))
                     + '</div></details>')
    return skal("Dagens lopp", "lopp.html", uppdaterad, html + "</section>")


# ---------------- Sida: Veckan ----------------
def sida_vecka(vecka, uppdaterad):
    spel = (vecka or {}).get("spel", [])
    dagnamn = ["måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag"]
    html = ('<section><h2>Veckans V-spel</h2><p class="note">Kommande V-omgångar på svenska banor. Startlistorna '
            'kommer ut några dagar innan, så omgångar längre fram kan saknas än. Chanserna är tidiga – oddsen '
            'har knappt börjat röra sig – och blir skarpare närmare start.</p>')
    if not spel:
        html += '<p class="empty">Veckovyn fylls i under nästa vaktpass.</p>'
    for dag in dict.fromkeys(a["dag"] for a in spel):
        d = datetime.fromisoformat(dag)
        html += f'<p class="dag">{dagnamn[d.weekday()].capitalize()} {d.day}/{d.month}</p>'
        for an in [a for a in spel if a["dag"] == dag]:
            sy = an["system"]["Balanserad"]
            jp = f' · 🎰 jackpott {kr(an["jackpott"])}' if an.get("jackpott") else ""
            spikar = [a for a in an["avdelningar"] if a["spik"]]
            html += (f'<details class="race"><summary><div class="rhead"><h3>{escape(an["typ"])} · {escape(an["bana"])}</h3>'
                     f'<span class="time">{str(an["start"])[11:16]}</span></div>'
                     f'<p class="note" style="margin:2px 0 0">{len(an["avdelningar"])} avdelningar{jp}</p>'
                     f'<p class="plain" style="margin-top:4px">{"Spikkandidat" if len(spikar)==1 else "Spikkandidater"}: '
                     + (", ".join(f'avd {a["avd"]}: <b>{a["hastar"][0]["nr"]} {escape(a["hastar"][0]["hast"])}</b>' for a in spikar) or "inga än")
                     + f'</p></summary><div class="rbody">'
                     f'<p class="plain" style="margin-top:10px">Botens förslag: <b>{sy["rader"]:.0f} rader för {kr(sy["kostnad"])}</b></p>'
                     f'<div class="sys">{escape(sy["val"].replace("/", " / "))}</div>'
                     f'<p class="note">Värdeindex {sy["vardeindex"]:.2f} (behövs ~{an["kravs"]:.2f}). Grön stapel = botens chans, '
                     f'gult streck = andel som spelat hästen. Grönt förbi gult = understreckad.</p>')
            html += _varde_html(an)
            for a in an["avdelningar"]:
                topp = a["hastar"][:5]
                skala = max(max(h["p"] for h in topp), max(h["streck"] for h in topp), 0.01)
                html += f'<p class="kicker" style="margin:16px 0 2px">Avd {a["avd"]} (lopp {a["lopp_nr"]}){" · spikkandidat" if a["spik"] else ""}</p>'
                for h in topp:
                    under = f'<div class="sinfo" style="margin-left:36px">{escape(h.get("kusk",""))}' + \
                            (f' · form {escape(h["form"])}' if h.get("form") else "") + '</div>'
                    html += _hast_rad(h["nr"], h["hast"], h["p"], h["streck"], skala) + under + \
                        (f'<div style="margin-left:36px">{_skal_html(h.get("skal"))}</div>' if h.get("skal") else "")
            html += "</div></details>"
    return skal("Veckan", "vecka.html", uppdaterad, html + "</section>")


# ---------------- Sida: Utveckling ----------------
def sida_utveckling(df, data_dir, rapport, uppdaterad):
    html = ('<section><h2>Botens utveckling</h2><p class="note">Här ser du om boten blir bättre. Allt bygger på '
            'låtsaspengar och på lopp som avgjorts efter att boten bestämt sig.</p>')
    r = df[df.status.isin(["vunnen", "förlorad"])].copy() if not df.empty else df
    # 0. Kort sagt: pengarna och vecka för vecka
    if len(r):
        html += _pengar_html(r, "Totalt sedan start")
        try:
            html += _facit_html(r)
        except Exception as e:      # appen ska alltid byggas
            print(f"  (facit i appen: {e})")
        rv = r.assign(vecka=pd.to_datetime(r.skapad).dt.strftime("v%V"), netto=r.utbetalning - r.insats)
        g = rv.groupby("vecka").agg(spel=("insats", "size"), satsat=("insats", "sum"), tillbaka=("utbetalning", "sum"),
                                    netto=("netto", "sum"), vunna=("status", lambda s: int((s == "vunnen").sum())))
        tab = "".join(f'<tr><td>{v}</td><td>{x.spel:.0f}</td><td>{x.satsat:.0f}</td><td>{x.tillbaka:.0f}</td>'
                      f'<td class="{"up" if x.netto >= 0 else "down"}">{x.netto:+.0f}</td><td>{x.vunna:.0f}</td></tr>'
                      for v, x in g.iterrows())
        html += figur("Vecka för vecka", "Vinst eller förlust varje vecka i kronor. Grönt = plusvecka, rött = minusvecka.",
                      stapeldiagram(list(g.index), list(g.netto), fmt=lambda v: f"{v:+.0f}"))
        html += (f'<table><tr><th>Vecka</th><th>Spel</th><th>Satsat</th><th>Tillbaka</th><th>Vinst</th><th>Vann</th></tr>'
                 f'{tab}</table>')
        if len(g) >= 2:
            a, b = g.iloc[-2], g.iloc[-1]
            ra, rb = a.tillbaka / a.satsat * 100, b.tillbaka / b.satsat * 100
            html += (f'<div class="klartext"><p>📊 <b>Blir boten bättre?</b> Förra veckan blev 100 kr {ra:.0f} kr, den här '
                     f'veckan {rb:.0f} kr. ' + ("Det går åt rätt håll." if rb > ra else "Det går lite sämre, men fortfarande plus." if rb >= 100 else "Det går sämre.")
                     + f' Men med {len(r)} spel är det fortfarande mycket slump – en enda stor Trio-vinst kan vända en '
                       'hel vecka. Först efter några hundra spel går det att säga säkert.</p></div>')
        else:
            html += ('<div class="klartext"><p>📊 <b>Blir boten bättre?</b> Det går att jämföra när boten har spelat i '
                     'minst två veckor.</p></div>')

    # 1. Kassan
    if len(r) >= 2:
        r["netto"] = r.utbetalning - r.insats
        r = r.sort_values("skapad")
        r["dag"] = r.skapad.astype(str).str[:10]
        per_dag = r.groupby("dag").netto.sum()
        kassa = config.BANKRULLE_START + per_dag.cumsum()
        etik = [d[5:].replace("-", "/") for d in per_dag.index]
        tab = "".join(f'<tr><td>{d}</td><td>{n:+.0f}</td><td>{k:.0f}</td></tr>' for d, n, k in zip(etik, per_dag, kassa))
        tabell = f'<table><tr><th>Dag</th><th>Netto</th><th>Kassa</th></tr>{tab}</table>'
        html += figur("Kassan dag för dag", f"Streckad linje = startkassan {kr(config.BANKRULLE_START)}.",
                      linjediagram(["start"] + etik, [("Kassan", [config.BANKRULLE_START] + list(kassa), "--s1", False)],
                                   nollinje=config.BANKRULLE_START), tabell)
        html += figur("Vinst eller förlust per dag", "Grönt = plusdag, rött = minusdag.",
                      stapeldiagram(etik, list(per_dag)), tabell)
        # per speltyp
        g = r.groupby("typ").agg(insats=("insats", "sum"), tillbaka=("utbetalning", "sum"), antal=("insats", "size"))
        g["roi"] = (g.tillbaka - g.insats) / g.insats * 100
        g["netto"] = g.tillbaka - g.insats
        tab = "".join(f'<tr><td>{escape(TYPNAMN.get(t, t))}</td><td>{x.antal:.0f}</td><td>{x.insats:.0f}</td>'
                      f'<td class="{"up" if x.netto >= 0 else "down"}">{x.netto:+.0f}</td></tr>'
                      for t, x in g.sort_values("netto", ascending=False).iterrows())
        html += _vardefacit_html(r)
        html += figur("Vilken spelform går bäst?", "Vinst eller förlust i kronor för varje spelform. * = korspool.",
                      stapeldiagram([TYPNAMN.get(t, t).replace(" (korspool)", "*") for t in g.index], list(g.netto),
                                    fmt=lambda v: f"{v:+.0f}"))
        html += (f'<table><tr><th>Spel</th><th>Antal</th><th>Satsat kr</th><th>Vinst kr</th></tr>{tab}</table>'
                 + vad("Varför går vissa spelformer bara minus?", "Spelformer med få spel har oftast inte hunnit träffa än. "
                       "Trio vinner kanske 1 gång på 20–50 spel, men betalar då 50–500 gånger insatsen. Det behövs många "
                       "spel innan siffrorna betyder något."))
    else:
        html += '<div class="figur"><h3>Kassan dag för dag</h3><p class="empty">Graferna över kassan dyker upp när boten har avgjorda spel.</p></div>'

    # 1b. Lärdomar från förlorade spel
    try:
        html += _lardomar_html(data_dir)
    except Exception as e:      # appen ska alltid byggas, även om analysen krånglar
        print(f"  (lärdomar i appen: {e})")
    # 2. Bot mot oddsen (från prognosloggen)
    pf, rf = Path(data_dir) / "prognoser.csv", Path(data_dir) / "resultat.csv"
    if pf.exists() and rf.exists():
        pr = pd.read_csv(pf).drop_duplicates(["lopp_id", "nr"], keep="last").merge(pd.read_csv(rf), on="lopp_id")
        pr["vann"] = (pr.nr == pr.vinnare).astype(int)
        lopp_n = pr.lopp_id.nunique()
        if lopp_n >= 5:
            vin = pr[pr.vann == 1].copy()
            vin["vecka"] = pd.to_datetime(vin.datum).dt.strftime("v%V")
            fav_b = pr.loc[pr.groupby("lopp_id").p.idxmax()].assign(vecka=lambda d: pd.to_datetime(d.datum).dt.strftime("v%V"))
            fav_m = pr.loc[pr.groupby("lopp_id").pm.idxmax()].assign(vecka=lambda d: pd.to_datetime(d.datum).dt.strftime("v%V"))
            veckor = sorted(vin.vecka.unique())
            bot = [fav_b[fav_b.vecka == v].vann.mean() * 100 for v in veckor]
            mark = [fav_m[fav_m.vecka == v].vann.mean() * 100 for v in veckor]
            fordel = (math.exp(np.mean(np.log(vin.p.clip(1e-6))) - np.mean(np.log(vin.pm.clip(1e-6)))) - 1) * 100
            tab = "".join(f'<tr><td>{v}</td><td>{b:.0f} %</td><td>{m:.0f} %</td></tr>' for v, b, m in zip(veckor, bot, mark))
            html += figur("Hur ofta vinner favoriten?",
                          f"Botens favorit (heldragen) mot oddsfavoriten (streckad), per vecka. Totalt {lopp_n} lopp. "
                          f"Botens chanser på vinnarna var i snitt <b>{fordel:+.1f} %</b> {'bättre' if fordel >= 0 else 'sämre'} än oddsens.",
                          linjediagram(veckor, [("Boten", bot, "--s1", False), ("Oddsen", mark, "--s2", True)],
                                       fmt=lambda v: f"{v:.0f} %"),
                          f'<table><tr><th>Vecka</th><th>Botens favorit</th><th>Oddsfavorit</th></tr>{tab}</table>')
            gr = pd.cut(pr.p, [0, .05, .1, .2, .3, .45, 1])
            kal = pr.groupby(gr, observed=True).agg(p=("p", "mean"), f=("vann", "mean"), n=("vann", "size"))
            kal = kal[kal.n >= 5]
            tab = "".join(f'<tr><td>{x.p*100:.0f} %</td><td>{x.f*100:.0f} %</td><td>{x.n}</td></tr>' for _, x in kal.iterrows())
            html += figur("Stämmer botens chanser?",
                          "Varje prick är en grupp hästar. Sa boten 20 % borde ungefär var femte vinna. Prickar nära "
                          "den streckade linjen betyder att boten är ärlig om sina chanser.",
                          kalibrering(list(zip(kal.p, kal.f, kal.n))),
                          f'<table><tr><th>Boten sa</th><th>Vann</th><th>Hästar</th></tr>{tab}</table>')
        else:
            html += f'<div class="figur"><h3>Boten mot oddsen</h3><p class="empty">{lopp_n} lopp avgjorda hittills – graferna kommer efter 5.</p></div>'
    else:
        html += '<div class="figur"><h3>Boten mot oddsen</h3><p class="empty">Fylls i när boten gjort sina första prognoser på riktiga lopp.</p></div>'

    # 2b. Snabbkvittot (huvudmåttet på om boten lär sig)
    html += _snabbkvitto_html(data_dir)

    # 3. Modellens test över tid
    hf = Path(data_dir) / "rapporthistorik.json"
    hist = json.loads(hf.read_text(encoding="utf-8")) if hf.exists() else []
    if hist:
        etik = [h["datum"][5:].replace("-", "/") for h in hist]
        ford = [(math.exp(h["loglik_bot"] - h["loglik_marknad"]) - 1) * 100 for h in hist]
        tab = "".join(f'<tr><td>{e}</td><td>{h["antal_lopp"]}</td><td>{f:+.2f} %</td>'
                      f'<td>{"" if "bytt" not in h else ("ny" if h["bytt"] else "🛡️ gamla behölls")}</td></tr>'
                      for e, h, f in zip(etik, hist, ford))
        html += figur("Försprång mot oddsen vid varje träning",
                      "Varje dag tränar boten om och testas på lopp den aldrig sett. Över noll = boten gissar vinnarna "
                      "bättre än oddsen, under noll = sämre. +2 % betyder att boten gav vinnarna i snitt 2 % högre chans än oddsen gjorde.",
                      linjediagram(etik, [("Försprång", ford, "--s1", False)], fmt=lambda v: f"{v:+.1f} %", nollinje=0),
                      f'<table><tr><th>Datum</th><th>Lopp</th><th>Försprång</th><th>Modell</th></tr>{tab}</table>')

    # 4. Vad den tittar på
    if rapport:
        vikter = sorted(rapport.get("vikter", {}).items(), key=lambda t: -abs(t[1]))[:10]
        vrad = "".join(f'<li><span>{escape(ETIKETT.get(k, k))}</span><span class="r {"up" if w > 0 else "down"}">'
                       f'{"ökar" if w > 0 else "minskar"} chansen</span></li>' for k, w in vikter)
        html += (f'<div class="figur"><h3>Det boten tittar mest på</h3><p class="note">De tio saker som påverkar botens '
                 f'chanser mest, viktigast först.</p><ul class="list">{vrad}</ul></div>')

    # 5. AI-forskaren
    bokfil, planfil = Path(data_dir) / "labbdagbok.json", Path(data_dir) / "forskning_plan.json"
    bok = json.loads(bokfil.read_text(encoding="utf-8")) if bokfil.exists() else []
    plan = json.loads(planfil.read_text(encoding="utf-8")) if planfil.exists() else None
    forsk = ""
    if plan:
        forsk += f'<li><span>⏳ {escape(plan["text"])}</span><span class="r note">planerad</span></li>'
    for b in reversed(bok[-8:]):
        forsk += (f'<li><span>{escape(b["text"])}<br><span class="note">{escape(b["datum"])} · bättre {b["battre_manader"]} av '
                  f'{len(b["manader"])} månader</span></span><span class="r"><span class="chip {"vunnen" if b["infors"] else "förlorad"}">'
                  f'{"infört" if b["infors"] else "förkastat"}</span></span></li>')
    html += ('<div class="figur"><h3>AI-forskaren</h3><p class="note">Varje måndag testas en idé för att göra boten bättre. '
             'Idén provas på gamla månader: blir boten bättre i de flesta månaderna förs den in (”infört”), annars '
             f'slängs den (”förkastat”). Reglerna bestäms innan testet körs, så slumpen inte kan lura boten.</p>{f"<ul class=list>{forsk}</ul>" if forsk else "<p class=empty>Första testet körs på måndag förmiddag.</p>"}</div>')
    return skal("Utveckling", "utveckling.html", uppdaterad, html + "</section>")


# ---------------- Ärligt facit ----------------
LOPPSPEL_TYPER = ("Vinnare", "Plats", "Trio", "Tvilling", "Plats-pool", "Trio-pool", "Tvilling-pool")


def _facit_html(r):
    """Resultat utan tur: utan V-spelen och utan den största vinsten, plus träffar mot väntat per speltyp.
    r = avgjorda spel."""
    if not len(r):
        return ""
    netto = lambda d: float(d.utbetalning.sum() - d.insats.sum()) if len(d) else 0.0
    lopp = r[r.typ.isin(LOPPSPEL_TYPER)]
    vsp = r[~r.typ.isin(LOPPSPEL_TYPER)]
    vinst = r.utbetalning - r.insats
    storsta = r.loc[vinst.idxmax()] if len(r) and vinst.max() > 0 else None
    utan_storsta = netto(r) - (float(storsta.utbetalning - storsta.insats) if storsta is not None else 0.0)
    kort = lambda rubrik, belopp, under: (f'<div class="stat"><b class="{"up" if belopp >= 0 else "down"}">{krt(belopp)}</b>'
                                          f'<span>{rubrik}<br>{under}</span></div>')
    html = ('<div class="figur"><h3>Ärligt facit</h3><p class="note">En enda stor V-vinst kan få kassan att se '
            'fin ut fast boten egentligen gissar sämre än oddsen. Här syns resultatet utan turen.</p><div class="stats">'
            + kort("Allt", netto(r), f"{len(r)} spel")
            + kort("Utan V-spel", netto(lopp), f"{len(lopp)} loppspel")
            + kort("Utan största vinsten", utan_storsta,
                   f"{escape(TYPNAMN.get(storsta.typ, storsta.typ))} {krt(float(storsta.utbetalning - storsta.insats))}" if storsta is not None else "")
            + '</div>')
    # Träffar mot väntat (bara loppspel – där betyder botens chans "vinner spelet")
    rader, sum_t, sum_v = "", 0, 0.0
    for typ, g in lopp.groupby("typ"):
        c = pd.to_numeric(g.chans, errors="coerce")
        if c.isna().all():
            continue
        t, v = int((g.status == "vunnen").sum()), float(c.clip(0, 1).sum())
        sum_t, sum_v = sum_t + t, sum_v + v
        dom = ("som väntat" if abs(t - v) <= max(1.5, 2 * math.sqrt(max(v, 0.25)))
               else "färre än väntat" if t < v else "fler än väntat")
        rader += (f'<tr><td>{escape(TYPNAMN.get(typ, typ))}</td><td>{len(g)}</td><td>{t}</td><td>{v:.1f}</td>'
                  f'<td class="{"down" if dom == "färre än väntat" else "up" if dom == "fler än väntat" else ""}">{dom}</td></tr>')
    if rader:
        html += ('<table><tr><th>Spel</th><th>Antal</th><th>Träffar</th><th>Väntat</th><th></th></tr>' + rader + '</table>')
        if sum_v >= 1:
            html += (f'<div class="klartext"><p>🎯 Boten träffade <b>{sum_t}</b> gånger i loppspelen och räknade själv med '
                     f'<b>{sum_v:.1f}</b>. ' + ("Den överskattar sig fortfarande – kalibreringen sänker chanserna mer framöver."
                                                 if sum_t < sum_v * 0.8 else "Den är ungefär ärlig om sina chanser."
                                                 if sum_t <= sum_v * 1.25 else "Den underskattar sig en aning.")
                     + '</p></div>')
    return html + '</div>'


# ---------------- Lärdomar från förlorade spel ----------------
def _vardefacit_html(r):
    """Ärligt facit för värdeläget jämfört med botens vanliga V-system."""
    sysr = r[r.typ.isin(config.SYSTEMSPEL)]
    if sysr.empty:
        return ""
    ar_varde = sysr.kommentar.astype(str).str.startswith("värdeläge")
    rad = ""
    for namn, d in (("💎 Värdeläget", sysr[ar_varde]), ("Vanliga systemet", sysr[~ar_varde])):
        if d.empty:
            rad += f'<tr><td>{namn}</td><td>0</td><td>–</td><td>–</td><td>–</td></tr>'
            continue
        ins, ut = d.insats.sum(), d.utbetalning.sum()
        netto = ut - ins
        rad += (f'<tr><td>{namn}</td><td>{len(d)}</td><td>{(d.utbetalning > 0).mean()*100:.0f} %</td>'
                f'<td>{ins:.0f}</td><td class="{"up" if netto >= 0 else "down"}">{netto:+.0f}</td></tr>')
    n = int(ar_varde.sum())
    varning = (f"Bara {n} avgjorda värdesystem – under 200 är det mest slump." if n < 200 else
               "Över 200 avgjorda värdesystem – nu börjar facit säga något.")
    return (f'<div class="figur"><h3>Värdeläget mot vanliga systemet</h3><p class="note">Billiga system med spikar som få '
            f'andra spelat, jämfört med botens vanliga V-system. Träff = någon vinst alls (även 5 eller 6 rätt). {varning}</p>'
            f'<div class="tabwrap"><table class="nw"><tr><th>System</th><th>Spel</th><th>Träff</th><th>Satsat kr</th>'
            f'<th>Netto kr</th></tr>{rad}</table></div></div>')


def _lardomar_html(data_dir):
    import analys
    import arena
    u = analys.las_lardomar(data_dir)
    if not u or not u.get("spel"):
        return ('<div class="figur"><h3>Lärdomar från förlorade spel</h3><p class="empty">Fylls i när de första '
                'spelen har avgjorts och analyserats.</p></div>')
    def namn(kalla):
        if kalla == "huvud":
            return "Huvudboten"
        b = arena.NAMN.get(kalla.split(":", 1)[1])
        return f'{b["ikon"]} {b["namn"]}' if b else kalla
    html = ('<div class="figur"><h3>Lärdomar från förlorade spel</h3><p class="note">Varje avgjort spel analyseras: '
            'var hästen kom, vem som vann och om oddset rörde sig efter spelet. Boten jämför sedan sina träffar med '
            'hur många den själv räknade med, i många olika grupper. Bara skillnader som är för stora för att vara '
            f'slump räknas som lärdomar. {u["spel"]} spel analyserade, {u["testade_grupper"]} grupper testade.</p>')
    if u["lardomar"]:
        html += "<ul class=list>" + "".join(
            f'<li><span>{escape(l["text"])}</span><span class="r"><span class="chip {"förlorad" if l["z"] < 0 else "vunnen"}">'
            f'{"mycket säker" if abs(l["z"]) >= 3 else "säker"}</span></span></li>' for l in u["lardomar"][:8]) + "</ul>"
        html += vad("Vad betyder säker?", "Boten räknar ut hur stor skillnaden är jämfört med vad slumpen brukar ge. "
                       "”Säker” = så stor att det nästan aldrig händer av ren tur. ”Mycket säker” = ännu tydligare.")
    else:
        html += ('<p><b>Inga säkra lärdomar ännu.</b> Alla skillnader ryms fortfarande inom slumpen. Det är bra: '
                 'boten lär sig inte in brus.</p>')
    fs = u.get("forsiktighet") or {}
    if fs:
        html += "<p class=kicker style='margin-top:14px'>Försiktighet i spelen just nu</p><ul class=list>" + "".join(
            f'<li><span>{escape(TYPNAMN.get(t, t))}<br><span class="note">{v["traffar"]} träffar på {v["spel"]} spel, '
            f'väntade {v["forvantat"]:.1f}</span></span><span class="r">chansen sänks {(1 - v["faktor"]) * 100:.0f} %</span></li>'
            for t, v in fs.items()) + "</ul>"
    kk = u.get("kalibrering_k") or {}
    if kk:
        html += "<p class=kicker style='margin-top:14px'>Hur mycket boten litar på sig själv</p><ul class=list>" + "".join(
            f'<li><span>{escape(TYPNAMN.get(t, t))}<br><span class="note">{v["traffar"]} träffar på {v["spel"]} spel, '
            f'väntade {v["forvantat"]:.1f} (efter kalibrering {v["forvantat_efter"]:.1f})</span></span>'
            f'<span class="r">{v["k"] * 100:.0f} %</span></li>' for t, v in kk.items()) + "</ul>"
    html += ('<p class="note" style="margin-top:10px">100 % = boten litar fullt på sin egen analys när den tror mer än '
             'oddsen. Lägre = den har haft fel för ofta och lutar sig mer mot oddsen. Tror boten mer än '
             f'{config.MAX_KVOT_SPEL:.0f} gånger så mycket som oddsen spelar den aldrig – så stora skillnader har nästan '
             'alltid varit botens misstag. Insatserna räknas alltid på startkassan, så en tursam vinst inte gör '
             'spelen större.</p></div>')
    # Varför förlorade huvudboten?
    o = (u.get("orsaker") or {}).get("huvud") or {}
    if o:
        tot = sum(o.values())
        tab = "".join(f'<tr><td>{escape(k)}</td><td>{v}</td><td>{v / tot * 100:.0f} %</td></tr>' for k, v in o.items())
        html += figur("Varför förlorade huvudboten?",
                      "Många ”nära” betyder att boten var på rätt spår. Många ”långt efter” betyder att den trodde fel.",
                      stapeldiagram([k.split(" (")[0] for k in o], [v / tot * 100 for v in o.values()],
                                    fmt=lambda v: f"{v:.0f} %"),
                      f'<table><tr><th>Orsak</th><th>Spel</th><th>Andel</th></tr>{tab}</table>')
    # Slutoddsmåttet (CLV)
    clv = u.get("clv") or {}
    if clv:
        bas = (clv.get("arena:favoriten") or {}).get("snitt")
        rader = sorted(clv.items(), key=lambda t: -t[1]["snitt"])
        tab = ""
        for k, v in rader:
            mot = "" if bas is None or k == "arena:favoriten" else f"{(math.exp(v['snitt'] - bas) - 1) * 100:+.1f} %"
            tab += (f'<tr><td>{escape(namn(k))}</td><td>{v["spel"]}</td>'
                    f'<td>{(math.exp(v["snitt"]) - 1) * 100:+.1f} %</td><td>{mot}</td></tr>')
        html += ('<div class="figur"><h3>Slog boten slutoddset?</h3><p class="note">Det snabbaste måttet på om en bot '
                 'är smart. Sjunker oddset efter att boten spelat (plus här) kom fler pengar på samma häst, alltså höll '
                 'marknaden med i efterhand. Det syns efter några veckor, långt före vinst och förlust. Favoritens '
                 'odds sjunker ofta lite ändå, så jämför med 📏 Favoriten.</p>'
                 f'<table><tr><th>Bot</th><th>Spel</th><th>Oddset sjönk</th><th>Mot Favoriten</th></tr>{tab}</table></div>')
    # Senaste förlusterna
    sen = u.get("senaste_forluster") or []
    if sen:
        rad = ""
        for f in sen:
            info = escape(f["skapad"][:16].replace("T", " "))
            if f.get("placering"):
                info += f" · kom {f['placering']}:a"
            if f.get("vinnare"):
                info += f" · nr {f['vinnare']} vann"
            rad += (f'<li><span>{_klartext(f["typ"], f["val"])}<br><span class="note">{info}</span></span>'
                    f'<span class="r"><span class="chip">{escape(f["orsak"])}</span></span></li>')
        html += f'<div class="figur"><h3>Senaste förlorade spelen</h3><ul class="list">{rad}</ul></div>'
    return html


# ---------------- Sida: Arenan (flera bottar mot varandra) ----------------
def _pct_tecken(x):
    return f"{x * 100:+.0f} %"


def sida_arena(df, gissn, uppdaterad):
    import arena
    antal = len(arena.BOTTAR) - sum(1 for b in arena.BOTTAR if b["baslinje"])
    html = (f'<section><h2>Arenan</h2><p class="lede">{antal} bottar lär sig och spelar på olika sätt, på exakt samma '
            f'lopp. Alla satsar {arena.INSATS} kr med låtsaspengar strax före start. 📏 Favoriten och 🎲 Slumpen är '
            f'måttstockar: en bot är bara intressant om den slår båda.</p>'
            '<div class="warn"><b>Var försiktig med vinnarna.</b> När många bottar tävlar blir någon bäst av ren tur. '
            f'Lita först på en bot som leder över minst 300 spel och flera veckor. Under {arena.MIN_SPEL_FOR_DOM} rättade '
            'spel är siffrorna mest slump.</div>')
    # 0. Vem gissar bäst? (alla lopp, inte bara de man spelat på)
    if gissn:
        skala_g = min(max([3.0] + [abs(g["fors"]) * 100 for g in gissn if g["nyckel"] != "fundamental"]), 10.0)
        rg = ""
        for g in gissn:
            bredd = min(abs(g["fors"]) * 100 / skala_g, 1) * 50
            spann = f' title="{g["lopp"]} lopp, slumpspann ±{2 * g["se"] * 100:.1f} %"' if g["se"] is not None else ""
            rg += (f'<div class="rb{" bas" if g["nyckel"] == "fundamental" else ""}"><span>{escape(g["namn"])}</span>'
                   f'<div class="zon"{spann}><i class="{"plus" if g["fors"] >= 0 else "minus"}" style="width:{bredd:.1f}%"></i></div>'
                   f'<span class="v"><span class="{"up" if g["fors"] >= 0 else "down"}">{g["fors"] * 100:+.1f} %</span></span></div>')
        n_lopp = max(g["lopp"] for g in gissn)
        ses = [g["se"] for g in gissn if g["nyckel"] != "fundamental" and g["se"] is not None]
        spann_text = f" Slumpens spelrum är just nu ungefär ±{2 * min(ses) * 100:.1f} procentenheter." if ses else ""
        html += ('<div class="figur"><h3>Vem gissar vinnaren bäst?</h3><p class="note">Varje modell jämförs med oddsen på alla '
                 f'{n_lopp} lopp som avgjorts. 0 % = lika bra som oddsen, plus = bättre. Det här är det säkraste måttet, '
                 f'eftersom varje lopp räknas och inte bara de man satsat på.{spann_text}</p>' + rg + '</div>')
    else:
        html += ('<div class="figur"><h3>Vem gissar vinnaren bäst?</h3><p class="empty">Fylls i när de första loppen har '
                 'avgjorts efter att bottarna gissat.</p></div>')
    if df.empty or not len(df):
        return skal("Arenan", "arena.html", uppdaterad, html + '<p class="empty">Inga spel ännu. Bottarna spelar '
                    'första gången strax före nästa svenska travlopp.</p></section>')
    tavla = arena.sammanfatta(df)

    # 1. Rangordning: avkastning per bot
    rangordnade = sorted(tavla, key=lambda t: (t["roi"] is None, -(t["roi"] or 0)))
    skala = max([30.0] + [abs(t["roi"]) * 100 for t in tavla if t["roi"] is not None])
    skala = min(skala, 100.0)
    rader = ""
    for t in rangordnade:
        if t["roi"] is None:
            zon, v = "", '<span class="note">–</span>'
        else:
            bredd = min(abs(t["roi"]) * 100 / skala, 1) * 50
            zon = f'<i class="{"plus" if t["roi"] >= 0 else "minus"}" style="width:{bredd:.1f}%"></i>'
            v = f'<span class="{"up" if t["roi"] >= 0 else "down"}">{_pct_tecken(t["roi"])}</span>'
        rader += (f'<div class="rb{" bas" if t["baslinje"] else ""}"><span>{t["ikon"]} {escape(t["namn"])}</span>'
                  f'<div class="zon" title="{t["rattade"]} rättade spel">{zon}</div><span class="v">{v}</span></div>')
    html += ('<div class="figur"><h3>Avkastning per satsad krona</h3><p class="note">Grönt är plus, rött är minus. '
             'ATG tar 15 % av varje krona, så en bot som spelar blint hamnar kring −15 %.</p>' + rader + '</div>')

    # 2. Tabell
    tab = ""
    for t in rangordnade:
        spann = f' <span class="note">±{2 * t["se"] * 100:.0f}</span>' if t["se"] is not None else ""
        roi = _pct_tecken(t["roi"]) if t["roi"] is not None else "–"
        traff = f'{t["traff"] * 100:.0f} %' if t["traff"] is not None else "–"
        tab += (f'<tr><td>{t["ikon"]} {escape(t["namn"])}</td><td>{t["rattade"]}</td><td>{traff}</td>'
                f'<td>{roi}{spann}</td><td>{t["netto"]:+.0f}</td></tr>')
    html += ('<div class="figur"><h3>Ställning</h3><p class="note">Rättade spel, andel träffar och avkastning. '
             '± är slumpens spelrum: ligger botens avkastning inom det är skillnaden mot noll inte bevisad.</p>'
             f'<div class="tabwrap"><table class="nw"><tr><th>Bot</th><th>Spel</th><th>Träff</th><th>Avkastning</th><th>Netto</th></tr>{tab}</table></div></div>')

    # 3. Kassa dag för dag för de bästa och måttstockarna
    r = df[df.status.isin(["vunnen", "förlorad"])].copy()
    if len(r):
        r["dag"] = r.skapad.astype(str).str[:10]
        r["netto"] = r.utbetalning - r.insats
        dagar = sorted(r.dag.unique())
        if len(dagar) >= 2:
            bast = [t for t in rangordnade if not t["baslinje"] and t["roi"] is not None][:3]
            valda = bast + [t for t in tavla if t["baslinje"] and t["roi"] is not None]
            farger = {"favoriten": "--s5", "slumpen": "--s5"}
            fargvar = iter(["--s1", "--s2", "--s3", "--s4"])
            serier = []
            for t in valda:
                per = r[r.bot == t["nyckel"]].groupby("dag").netto.sum().reindex(dagar, fill_value=0).cumsum()
                serier.append((t["namn"], [float(v) for v in per], farger.get(t["nyckel"]) or next(fargvar), t["baslinje"]))
            etik = [d[5:].replace("-", "/") for d in dagar]
            tabell = "".join(f'<tr><td>{n}</td><td>{v[-1]:+.0f}</td></tr>' for n, v, _, _ in serier)
            html += figur("Vinst och förlust över tid",
                          "Hur många låtsaskronor varje bot tjänat eller förlorat sammanlagt. De tre bästa botarna och måttstockarna (streckade).",
                          linjediagram(etik, serier, fmt=lambda v: f"{v:+.0f}", nollinje=0),
                          f'<table><tr><th>Bot</th><th>Netto kr</th></tr>{tabell}</table>')

    # 4. Så tänker varje bot
    tank = ""
    for t in tavla:
        text, klass = arena.dom(t, tavla)
        tank += (f'<details><summary>{t["ikon"]} {escape(t["namn"])} <span class="chip {klass}">{escape(text)}</span></summary>'
                 f'<p>{escape(t["forklaring"])}</p></details>')
    html += f'<div class="figur"><h3>Så tänker varje bot</h3>{tank}</div>'

    # 5. Senaste spelen
    senaste = df.sort_values("skapad", kind="stable").tail(14).iloc[::-1]
    rad = ""
    for _, x in senaste.iterrows():
        b = arena.NAMN.get(x.bot, {"ikon": "", "namn": x.bot})
        chip = f'<span class="chip {x.status}">{escape(str(x.status))}</span>'
        rad += (f'<li><span>{b["ikon"]} {escape(b["namn"])} · lopp {escape(str(x.lopp_id).split("_")[-1])}<br>'
                f'<span class="note">{int(x.nr)} {escape(str(x.hast))} · odds {x.odds:.2f}</span></span>'
                f'<span class="r">{chip}</span></li>')
    html += f'<div class="figur"><h3>Senaste spelen</h3><ul class="list">{rad}</ul></div>'
    return skal("Arenan", "arena.html", uppdaterad, html + "</section>")


# ---------------- Sida: Hjälp ----------------
# ---------------- Sida: Hästregistret ----------------
REGISTER_JS = r"""
const $ = s => document.querySelector(s);
let INDEX = [], FILER = {};
const km = s => s ? `${Math.floor(s/60)}.${String(Math.floor(s%60)).padStart(2,'0')},${Math.round((s*10)%10)}` : '–';
const pc = p => p == null ? '–' : (p*100 < 1 ? '<1' : Math.round(p*100)) + ' %';
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const datum = d => d ? d.slice(8,10).replace(/^0/,'') + '/' + d.slice(5,7).replace(/^0/,'') : '';
const KON = {s:'sto', v:'valack', h:'hingst'};
const plac = s => s[8] ? (s[7] ? s[7] + 'g' : 'g') : (s[7] === 0 ? '0' : (s[7] ?? '–'));

function rad(h) {
  const snart = h[5] ? `<span class="chip öppen">startar ${datum(h[5])} ${h[5].slice(11,16)}</span>` : '';
  return `<li><a href="#${h[0]}" style="color:inherit;text-decoration:none;flex:1"><b>${esc(h[1])}</b><br>
    <span class="note">${h[2] ? h[2] + ' år' : ''} ${KON[h[3]] || ''} · ${h[6]} starter, ${h[7]} segrar</span></a>
    <span class="r">${snart}</span></li>`;
}

function visaLista() {
  const q = $('#sok').value.trim().toLowerCase();
  let ut, rubrik;
  if (q.length < 2) {
    const d = new Date(Date.now() - 5*60000), z = n => String(n).padStart(2,'0');
    const nu = `${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}T${z(d.getHours())}:${z(d.getMinutes())}`;
    ut = INDEX.filter(h => h[5] && h[5] >= nu).sort((a,b) => a[5].localeCompare(b[5])).slice(0, 80);
    rubrik = ut.length ? `Startar snart (${ut.length})` : 'Skriv minst två bokstäver för att söka';
  } else {
    const borjar = INDEX.filter(h => h[1].toLowerCase().startsWith(q));
    const inne = INDEX.filter(h => !h[1].toLowerCase().startsWith(q) && h[1].toLowerCase().includes(q));
    ut = borjar.concat(inne).slice(0, 60);
    rubrik = ut.length ? `${borjar.length + inne.length} träffar` : 'Ingen häst med det namnet ännu';
  }
  $('#lista').innerHTML = `<p class="kicker" style="margin-top:14px">${rubrik}</p><ul class="list">${ut.map(rad).join('')}</ul>`;
}

function formkurva(st) {
  const s = st.filter(x => x[7] != null).slice(0, 15).reverse();
  if (s.length < 2) return '';
  const W = 320, H = 130, x = i => 24 + i * (W - 40) / (s.length - 1);
  const y = p => 12 + ((p >= 1 && p <= 8 ? p : 9) - 1) * (H - 30) / 8;
  const pts = s.map((v,i) => `${x(i)},${y(v[7])}`).join(' ');
  const prick = s.map((v,i) => `<circle cx="${x(i)}" cy="${y(v[7])}" r="4.5" fill="${v[7]===1?'var(--up)':v[7]>=1&&v[7]<=3?'var(--acc)':'var(--soft)'}"/>`).join('');
  const etik = [1,3,5,8].map(p => `<text x="2" y="${y(p)+4}">${p}</text>`).join('') + `<text x="2" y="${y(9)+4}">0</text>`;
  return `<div class="figur"><h3>Formkurvan</h3><p class="note">Placering i de senaste ${s.length} starterna, äldst till vänster. Grön = vann, blå = topp 3, 0 = oplacerad eller galopp.</p>
    <svg viewBox="0 0 ${W} ${H}">${etik}<polyline points="${pts}" fill="none" stroke="var(--line)" stroke-width="2"/>${prick}</svg></div>`;
}

function kmkurva(st) {
  const s = st.filter(x => x[9]).slice(0, 15).reverse();
  if (s.length < 2) return '';
  const lo = Math.min(...s.map(v => v[9])), hi = Math.max(...s.map(v => v[9]));
  const W = 320, H = 130, x = i => 34 + i * (W - 50) / (s.length - 1);
  const y = v => 14 + (hi === lo ? 0.5 : (v - lo) / (hi - lo)) * (H - 34);
  const pts = s.map((v,i) => `${x(i)},${y(v[9])}`).join(' ');
  return `<div class="figur"><h3>Km-tider</h3><p class="note">Fart per kilometer i de senaste starterna. Högre upp = snabbare. Bästa ${km(lo)}.</p>
    <svg viewBox="0 0 ${W} ${H}"><text x="0" y="${y(lo)+4}">${km(lo)}</text><text x="0" y="${y(hi)+4}">${km(hi)}</text>
    <polyline points="${pts}" fill="none" stroke="var(--acc)" stroke-width="2.5"/>
    ${s.map((v,i) => `<circle cx="${x(i)}" cy="${y(v[9])}" r="3.5" fill="var(--acc)"/>`).join('')}</svg></div>`;
}

async function visaHast(id) {
  const fil = id % 32;
  if (!FILER[fil]) FILER[fil] = await (await fetch(`hastar/${fil}.json`)).json();
  const h = FILER[fil][String(id)];
  if (!h) { $('#hast').innerHTML = '<p class="empty">Hittade inte hästen.</p>'; return; }
  const sum = h.sum || {}, liv = h.liv || [];
  const ped = h.far ? ` · e. ${esc(h.far)}${h.mor ? ' u. ' + esc(h.mor) : ''}${h.morfar ? ' (' + esc(h.morfar) + ')' : ''}` : '';
  let html = `<p style="margin:14px 0 0"><a href="#" onclick="history.back();return false">← Tillbaka</a></p>
    <h2 style="margin-top:10px">${esc(h.n)}</h2>
    <p class="note">${h.a ? h.a + ' år' : ''} ${esc(h.k || '')}${ped}</p>
    <p class="note">${[h.tr && 'Tränare ' + esc(h.tr), h.hem && 'Hemmabana ' + esc(h.hem), h.ag && 'Ägare ' + esc(h.ag), h.upp && 'Uppfödare ' + esc(h.upp)].filter(Boolean).join(' · ')}</p>`;
  if (h.nasta) {
    const np = h.nasta_p ? ` Boten ger den <b>${pc(h.nasta_p[0])}</b> vinstchans, oddsen ${pc(h.nasta_p[1])}.` : '';
    html += `<div class="nu">🏇 <b>Nästa start:</b> ${datum(h.nasta[0])} kl ${h.nasta[0].slice(11,16)}, ${esc(h.nasta[1] || '')} lopp ${h.nasta[2].split('_').pop()}, nr ${h.nasta[3]}${h.nasta[4] ? ', kusk ' + esc(h.nasta[4]) : ''}.${np}</div>`;
  }
  const n = liv[0] ?? sum.starter, s1 = liv[1] ?? sum.seger, s3 = liv.length ? (liv[1]||0)+(liv[2]||0)+(liv[3]||0) : sum.topp3;
  html += `<div class="stats">
    <div class="stat"><b>${n ?? 0}</b><span>starter i livet</span></div>
    <div class="stat"><b>${n ? Math.round(100*s1/n) : 0} %</b><span>segrar (${s1 ?? 0})</span></div>
    <div class="stat"><b>${n ? Math.round(100*s3/n) : 0} %</b><span>topp 3</span></div>
    <div class="stat"><b>${km(sum.basta_km)}</b><span>bästa km-tid här</span></div>
    <div class="stat"><b>${esc(h.rek || '–')}</b><span>rekord</span></div>
    <div class="stat"><b>${liv[4] != null ? Math.round(liv[4]).toLocaleString('sv-SE') + ' kr' : '–'}</b><span>intjänat</span></div></div>`;
  const mo = sum.mot_odds || [0, 0, 0];
  if (mo[2] >= 3) {
    const dom = mo[0] > mo[1] * 1.3 + 0.5 ? 'vinner <b>oftare</b> än oddsen säger – spelarna har underskattat den'
              : mo[0] < mo[1] * 0.7 - 0.5 ? 'vinner <b>mer sällan</b> än oddsen säger – spelarna har överskattat den'
              : 'vinner ungefär så ofta som oddsen säger';
    html += `<div class="klartext"><p>📊 <b>Mot oddsen:</b> ${mo[0]} segrar på ${mo[2]} starter med odds. Oddsen räknade med ${mo[1].toFixed(1).replace('.', ',')}. Hästen ${dom}.${mo[2] < 15 ? ' (Få starter – kan vara slump.)' : ''}</p></div>`;
  }
  const st = h.s || [];
  html += formkurva(st) + kmkurva(st);
  const bed = st.filter(x => x[11] != null && x[7] != null).slice(0, 10);
  if (bed.length) {
    html += `<div class="figur"><h3>Vad boten trodde</h3><p class="note">Botens vinstchans före loppet mot oddsens, och hur det gick.</p><ul class="list">` +
      bed.map(x => `<li><span>${datum(x[0])} ${esc(x[1] || '')}<br><span class="note">Boten ${pc(x[11])} · oddsen ${pc(x[12])}</span></span>
        <span class="r"><span class="chip ${x[7]===1?'vunnen':''}">${x[7]===1?'vann':'kom ' + plac(x)}</span></span></li>`).join('') + '</ul></div>';
  }
  if (st.length) {
    html += `<div class="figur"><h3>Alla starter boten känner till</h3><table><tr><th>Datum</th><th>Bana</th><th>Distans</th><th>Kusk</th><th>Plac</th><th>Km</th><th>Odds</th></tr>` +
      st.map(x => `<tr><td>${datum(x[0])}</td><td>${esc((x[1]||'').slice(0,10))}</td><td>${x[3] || ''}${x[4] || ''}${x[5] ? ':' + x[5] : ''}</td>
        <td>${esc((x[6]||'').split(' ').pop())}</td><td>${plac(x)}</td><td>${km(x[9])}</td><td>${x[10] ? x[10].toFixed(1) : '–'}</td></tr>`).join('') +
      `</table><p class="note" style="margin-top:8px">Distans: a = autostart, v = voltstart, :n = spår. Plac 0 = oplacerad eller diskad, g = galopp.</p></div>`;
  }
  $('#hast').innerHTML = html;
  window.scrollTo(0, 0);
}

function route() {
  const id = parseInt(location.hash.slice(1));
  $('#soket').style.display = id ? 'none' : '';
  $('#hast').style.display = id ? '' : 'none';
  if (id) visaHast(id); else visaLista();
}

fetch('hastar/index.json').then(r => r.json()).then(d => {
  INDEX = d.hastar;
  $('#antal').textContent = INDEX.length.toLocaleString('sv-SE');
  $('#sok').addEventListener('input', visaLista);
  window.addEventListener('hashchange', route);
  route();
}).catch(() => { $('#lista').innerHTML = '<p class="empty">Registret byggs vid nästa körning.</p>'; });
"""


def sida_register(uppdaterad):
    html = ('<section><h2>Hästregistret</h2><p class="note">Alla <b id="antal">…</b> hästar boten har sett, med '
            'starter, form, km-tider, stamtavla och vad boten trodde inför loppen. Fylls på efter varje körning.</p>'
            '<div id="soket"><input id="sok" type="search" autocomplete="off" placeholder="Sök häst, t.ex. Hulte Rebecca" '
            'style="width:100%;font:inherit;padding:12px 14px;border-radius:12px;border:1px solid var(--line);'
            'background:var(--paper);color:var(--ink);margin-top:10px"><div id="lista"></div></div>'
            '<div id="hast" style="display:none"></div></section>'
            f'<script>{REGISTER_JS}</script>')
    return skal("Hästar", "hastar.html", uppdaterad, html, uppdatera=False)


def sida_hjalp(uppdaterad):
    fragor = [
        ("💰 Satsat, tillbaka och vinst", "Satsat = alla kronor boten lagt på spel. Tillbaka = det den fått utbetalt på "
         "spelen som gick in. Vinst = tillbaka minus satsat. Är vinsten minus har boten förlorat pengar."),
        ("💰 Låtsaskassan", f"Boten började med {kr(config.BANKRULLE_START)} i låtsaspengar. Kassan är startpengarna plus "
         "all vinst eller minus all förlust. Inga riktiga pengar används."),
        ("💰 \"100 kr blev …\" och avkastning", "Ett enkelt sätt att se om boten går plus. Har 100 kr blivit 130 kr har boten "
         "tjänat 30 kr per 100 kr = +30 % avkastning. Blir 100 kr bara 85 kr är det −15 %, ungefär vad man får om man "
         "spelar på måfå (ATG behåller resten)."),
        ("💰 Varför vinner boten så sällan?", "Boten spelar mycket Trio, där man måste pricka tre hästar i rätt ordning. "
         "Det går in sällan, men betalar ofta 50–500 gånger insatsen. Därför är det normalt att bara några procent av "
         "spelen vinner – det viktiga är om pengarna tillbaka blir fler än pengarna in."),
        ("🧠 Hur bestämmer sig boten?", "1) Den räknar ut varje hästs chans. 2) Den jämför med oddset, som visar vad alla "
         "andra spelare tror. 3) Tror boten tydligt mer på hästen än oddset gör, är hästen \"för billig\" och boten spelar. "
         "4) Efter loppet rättar den sig själv och varje dag lär den om sig. En säkerhetsspärr ser till att en ny modell "
         "bara tas i bruk om den inte gissar sämre än den gamla på lopp ingen av dem sett."),
        ("🧠 Varför tror boten olika mot oddsen?", "Oddsen är folkets gissning. Boten tittar på samma saker men väger dem "
         "på sitt eget sätt (se ✓ och ✗ vid varje häst). Ibland ser den något folket missar – där finns vinsten. Ibland "
         "har folket rätt – då förlorar boten."),
        ("📈 Försprång mot oddsen", "Hur mycket bättre boten är än oddsen på att peka ut vinnare, testat på lopp den inte "
         "tränats på. Över 0 % = bättre än oddsen. Det är svårt – de flesta modeller hamnar strax under 0."),
        ("📈 Slumpens spelrum (±)", "Med få spel kan resultatet bero på tur. ± visar hur mycket siffran kan svänga bara av "
         "slump. Är en bot +5 % ± 20 % är den inte bevisat bra än."),
        ("🔎 Snabbkvittot", "Visar om oddsen på hästarna boten gillar sjunker fram till start, jämfört med andra hästar med samma "
         "odds. Sjunker de har marknaden hållit med boten i sista stund. Mäts på alla hästar i alla lopp, så det syns "
         "efter några dagar – vinst och förlust tar månader. ± visar hur mycket som kan vara slump."),
        ("📈 Slog boten slutoddset?", "Om oddset sjunker efter att boten spelat har fler spelare satsat på samma häst efteråt. "
         "Då höll marknaden med boten – ett tidigt tecken på att den är smart, innan vinsterna hunnit visa det."),
        ("Vad gör boten?", f"Hela tävlingsdagen vaktar den loppen. Den väcker sig själv: när ett pass "
         "är klart sover den tills det är 30 minuter kvar till nästa lopp och startar då nästa pass, så inga lopp missas. Från 30 minuter före varje "
         f"svenskt travlopp kollar den oddsen varje minut. {config.SPELA_FORE_MIN} minuter före start räknar den ut varje hästs chans "
         "och spelar med låtsaspengar om oddset är för bra för att stämma. Efter loppet rättar den sig själv."),
        ("Hur läser jag startlistan?", "Varje häst visar kusk och tränare, kön och ålder, spår och distans, rekord (km-tid, "
         "a = autostart, M/L/K = medel/lång/kort distans), form (senaste placeringarna, nyast först: 0 = oplacerad, "
         "g = galopp, d = diskad), dagar sedan senaste start, antal starter med segrar-andra-tredje, intjänat och skor. "
         "Till höger står oddset och botens chans."),
        ("Vad betyder ✓ och ✗?", "Det är botens skäl. ✓ drar upp chansen och ✗ drar ner den, jämfört med de andra hästarna "
         "i samma lopp. Till exempel '✓ toppkusk' eller '✗ har tillägg'. Boten väger också in oddsen, så skälen förklarar "
         "varför den ibland tror mer eller mindre än marknaden."),
        ("Odds", "Hur mycket du får tillbaka per krona. Odds 4,00 betyder att 10 kr blir 40 kr om du vinner."),
        ("Chans och värde", f"Har en häst 30 % chans men odds 4,00 får du i snitt tillbaka 0,30 × 4 = 1,20 kr per satsad krona, "
         f"alltså +20 % värde. Boten spelar bara när värdet är minst {config.MIN_OVERVARDE*100:.0f} %."),
        ("Vinnare, Plats, Trio, Tvilling", "Vinnare: hästen ska vinna. Plats: topp 3 (topp 2 om 5–7 hästar startar). "
         "Tvilling: två hästar blir etta och tvåa i valfri ordning. Trio: tre hästar i exakt rätt ordning."),
        ("🔀 Korspool", "ATG har en pott för varje spelform. Ibland är potterna oense, till exempel betalar Plats mer än "
         "vinnaroddsen säger att den borde. Då spelar boten utan att behöva lita på sin egen spådom."),
        ("▲ Spelas ner", "Oddset har sjunkit de senaste minuterna, alltså strömmar pengar in på hästen. Sena pengar kommer ofta "
         "från folk som vet något. ▼ betyder tvärtom."),
        ("AI-betyg", "Claude läser ATG:s korta kommentar om hästen och ger −2 till +2. Används med försiktig vikt tills "
         "det finns 300 lopp med betyg – då lär sig boten själv hur mycket betyget är värt."),
        ("Streck och spikkandidat", "Streck = hur stor andel av V-spelarna som valt hästen. Har en häst högre chans än streck "
         "är den understreckad, och vinner den delar färre på potten. Spikkandidat = boten ger hästen minst 45 % chans."),
        ("Värdeläget 💎", "Ett billigt V-system (högst 50 kr) som bara tar med hästar där boten tror mer än streckprocenten. "
         "Värdespik = en ensam häst i en avdelning som boten ger minst 25 % chans och minst 20 % mer än strecket. Det träffar "
         "sällan men betalar mycket när det går in. Pappersspelas och får ett eget facit under Utveckling."),
        ("Värdeindex och jackpott", "Hur mycket bättre botens V-system är än genomsnittsspelarens. ATG tar 35 % på V-spel, "
         "så det behövs ungefär 1,5 för att gå plus. På jackpottdagar finns extra pengar i potten och kravet blir lägre."),
        ("Grafen 'Stämmer botens chanser?'", "När boten säger 20 % ska ungefär var femte sådan häst vinna. Ligger prickarna "
         "nära den streckade linjen är boten ärlig om sina chanser."),
        ("🎯 Kalibrering och tak", f"Boten lär sig per spelform hur mycket den kan lita på sig själv när den tror mer än "
         f"oddsen. Tror den mer än {config.MAX_KVOT_SPEL:.0f} gånger oddsens chans spelar den aldrig – så stora skillnader "
         "har nästan alltid varit botens misstag. Insatsen räknas alltid på startkassan, så tursamma vinster gör inte "
         "spelen större."),
        ("🐴 Hästregistret", "Allt boten vet om varje häst: starter, form, km-tider, stamtavla och vad boten trodde inför "
         "loppen. Sök på namnet under Hästar. Fylls på varje kväll."),
        ("🌦 Vädret", "Temperatur, regn senaste dygnet och vind från SMHI:s närmaste station visas vid varje lopp. Boten "
         "använder det inte i sina chanser ännu – det testas igen i mars när en hel vinter med väder finns."),
        ("Varför spelar boten så sällan?", "De flesta lopp saknar värde. ATG tar 15–35 % av varje insats, så den som spelar "
         "på allt förlorar. Att avstå är en del av strategin."),
        ("Vad är Arenan?", "Flera bottar spelar Vinnare på exakt samma lopp med 10 kr per spel och låtsaspengar. De skiljer sig "
         "åt i hur de lär sig (hård eller lös broms, bara färsk data, snitt av alla) och hur de väljer spel. Favoriten och "
         "Slumpen är måttstockar. Med många bottar blir någon bäst av ren tur, så lita bara på en som slår måttstockarna över "
         "många spel och flera veckor."),
        ("Notiser i mobilen", f"Starka spel (+{config.NOTIS_OVERVARDE*100:.0f} % eller mer) och dagens resultat kommer som notis "
         "i appen ntfy."),
    ]
    html = ('<section><h2>Hjälp och ordlista</h2>' + "".join(
        f"<details><summary>{escape(f)}</summary><p>{escape(s)}</p></details>" for f, s in fragor)
        + '<p class="note" style="margin-top:16px">Allt är låtsaspengar. De flesta som spelar på trav förlorar i längden. '
          'Spela ansvarsfullt – Stödlinjen 020-81 91 00.</p></section>')
    return skal("Hjälp", "hjalp.html", uppdaterad, html, uppdatera=False)


# ---------------- Sida: Översikt ----------------
def _snabbkvitto_html(data_dir, kort=False):
    """Kortet 'Lär sig boten?' – slutoddsmåttet för alla hästar boten gillar (analys.snabbkvitto)."""
    try:
        import analys
        k = analys.snabbkvitto(data_dir)
    except Exception as e:
        print(f"  (snabbkvittot kunde inte räknas: {e})")
        k = None
    if not k:
        return ('<div class="figur"><h3>🔎 Lär sig boten? – snabbkvittot</h3><p class="empty">Fylls i när boten gjort '
                'prognoser på minst ett par hundra hästar med kända slutodds.</p></div>')
    pct = (math.exp(k["snitt"]) - 1) * 100
    fel = (math.exp(2 * k["se"]) - 1) * 100
    if k["z"] >= 2:
        dom = (f'✅ <b>Ja, tecken på det.</b> Hästarna boten gillar fick i snitt <b class="up">{pct:+.1f} %</b> lägre '
               f'odds fram till start än andra hästar med samma odds (± {fel:.1f} % av ren slump).')
    elif k["z"] <= -2:
        dom = (f'⚠️ <b>Nej, tvärtom.</b> Hästarna boten gillar fick i snitt <b class="down">{-pct:.1f} %</b> högre odds '
               f'fram till start än andra hästar med samma odds (± {fel:.1f} % av ren slump).')
    else:
        dom = (f'➖ <b>Inte bevisat än.</b> {pct:+.1f} % ± {fel:.1f} % – skillnaden kan vara slump. Det behövs fler lopp.')
    text = (f'<p class="plain">{dom}</p><p class="note">Mätt på {k["hastar"]} hästar boten trodde mer på än oddsen '
            f'({escape(k["fran"])} – {escape(k["till"])}). Sjunker oddset efter botens beslut kom fler pengar på hästen i sista '
            'stund – marknaden höll med boten. Det syns efter några dagar, långt innan vinster och förluster säger något. '
            'Det bevisar inte vinst: en del av det kommer av att boten själv följer hur oddsen rör sig.</p>')
    if kort or len(k["veckor"]) < 2:
        return f'<div class="figur"><h3>🔎 Lär sig boten? – snabbkvittot</h3>{text}</div>'
    etik = [v["vecka"][5:] for v in k["veckor"]]
    vals = [(math.exp(v["snitt"]) - 1) * 100 for v in k["veckor"]]
    return figur("🔎 Lär sig boten? – snabbkvittot vecka för vecka",
                 "Över noll = oddsen på botens hästar sjönk mer än för andra hästar med samma odds (bra). Stiger linjen lär sig boten.",
                 linjediagram([f"v{e}" for e in etik], [("Snabbkvitto", vals, "--s1", False)], fmt=lambda v: f"{v:+.1f} %", nollinje=0),
                 text)


def _sparr_html(data_dir):
    """Senaste omträningen: bytte boten modell eller stoppade säkerhetsspärren den nya?"""
    hf = Path(data_dir) / "rapporthistorik.json"
    hist = json.loads(hf.read_text(encoding="utf-8")) if hf.exists() else []
    sen = [h for h in hist if "bytt" in h]
    if not sen:
        return ""
    h = sen[-1]
    ikon = "🔄" if h["bytt"] else "🛡️"
    return (f'<p class="plain" style="margin-top:10px">{ikon} <b>Senaste omträningen ({escape(h["datum"])}):</b> '
            f'{escape(h["varfor"][:1].upper() + h["varfor"][1:])}. Tränad på {h["antal_lopp"]:,} lopp.</p>').replace(",", " ")


def sida_oversikt(df, bank, status, program, nu, uppdaterad):
    rattade = df[df.status.isin(["vunnen", "förlorad"])] if not df.empty else df
    ins = float(rattade.insats.sum()) if len(rattade) else 0.0
    tillb = float(rattade.utbetalning.sum()) if len(rattade) else 0.0
    roi = (tillb - ins) / ins * 100 if ins else 0.0
    traff = (rattade.status == "vunnen").mean() * 100 if len(rattade) else 0.0
    oppna = int((df.status == "öppen").sum()) if not df.empty else 0
    diff = bank - config.BANKRULLE_START

    # Vad händer nu?
    try:
        senast = datetime.fromisoformat(status.get("senast", "2000-01-01 00:00"))
    except ValueError:
        senast = datetime(2000, 1, 1)
    if (nu - senast).total_seconds() < 15 * 60:
        nasta = status.get("nasta")
        nu_text = "🟢 <b>Boten vaktar just nu</b> och kollar oddsen varje minut."
        if nasta:
            nu_text += (f' Nästa lopp: <b>{escape(nasta["bana"])} lopp {nasta["nr"]} kl {str(nasta["start"])[11:16]}</b>. '
                        f'Den bestämmer sig {config.SPELA_FORE_MIN} min före start.')
    else:
        nu_text = "😴 <b>Boten vilar.</b> Väckarklockan startar nästa vaktpass 30–60 minuter före nästa lopp."
    if oppna:
        nu_text += f" {oppna} spel väntar på resultat."
    idag = nu.date().isoformat()
    idag_df = df[df.skapad.astype(str).str.startswith(idag)] if not df.empty else df
    idag_r = idag_df[idag_df.status.isin(["vunnen", "förlorad"])] if len(idag_df) else idag_df
    if len(idag_r):
        n = idag_r.utbetalning.sum() - idag_r.insats.sum()
        nu_text += f' Idag: <b class="{"up" if n >= 0 else "down"}">{n:+,.0f} kr</b>.'.replace(",", " ")

    # Den här veckan mot förra
    vecka_html = ""
    if len(rattade):
        v = pd.to_datetime(rattade.skapad).dt.strftime("%G-%V")
        denna, forra = nu.strftime("%G-%V"), (nu - pd.Timedelta(days=7)).strftime("%G-%V")
        def rad(namn, x):
            if not len(x):
                return f'<li><span>{namn}</span><span class="r note">inga spel</span></li>'
            n = x.utbetalning.sum() - x.insats.sum()
            return (f'<li><span>{namn}<br><span class="note">{len(x)} spel · satsat {kr(x.insats.sum())}</span></span>'
                    f'<span class="r"><b class="{"up" if n >= 0 else "down"}">{krt(n)}</b></span></li>')
        vecka_html = ('<ul class="list">' + rad("Den här veckan", rattade[v == denna])
                      + rad("Förra veckan", rattade[v == forra]) + "</ul>")

    # Snart start
    def kommande(an):
        try:
            return datetime.fromisoformat(str(an["start"])[:19]) > nu
        except ValueError:
            return False
    lopp = sorted([a for a in status.get("lopp", {}).values() if kommande(a)], key=lambda a: a["start"])
    lopp_html = "".join(_lopp_kort(a) for a in lopp[:4]) or \
        '<p class="empty">Inga lopp inom 45 minuter just nu.</p>'
    system = sorted([a for a in status.get("system", {}).values() if kommande(a)], key=lambda a: a["start"])
    sys_html = "".join(_system_kort(a) for a in system[:2])

    # Dagens spel
    if len(idag_df):
        # Vinsterna först, sedan väntande och sist förlusterna – så syns det som gick bra direkt
        ordn = {"vunnen": 0, "öppen": 1, "förlorad": 2}
        idag_s = idag_df.assign(_o=idag_df.status.map(ordn).fillna(1)).sort_values(["_o", "skapad"], ascending=[True, False])
        dagens = (_summa_html(idag_r, int((idag_df.status == "öppen").sum()), "Idag")
                  + '<ul class="list">' + "".join(_spel_rad(r) for _, r in idag_s.iterrows()) + '</ul>')
    else:
        senaste = rattade.sort_values("skapad", ascending=False).head(15) if len(rattade) else rattade
        dagens = '<p class="empty">Inga spel ännu idag.</p>'
        if len(senaste):
            dagens += ('<p class="kicker" style="margin-top:14px">Senast avgjorda spel</p>'
                       + _summa_html(senaste, 0, f"Senaste {len(senaste)} spelen")
                       + '<ul class="list">' + "".join(_spel_rad(r, med_datum=True) for _, r in senaste.iterrows()) + '</ul>')

    # Hur gick botens favoriter idag?
    favtext = ""
    klara = [p for p in (program or {}).get("lopp", {}).values() if p.get("status") == "results"
             and any(h.get("placering") == 1 for h in p["hastar"])]
    if klara:
        ratt = sum(1 for p in klara if next(h for h in p["hastar"] if h["nr"] == p["favorit"]).get("placering") == 1)
        favtext = (f'<p class="plain" style="margin-top:14px">🎯 Botens favorit har vunnit <b>{ratt} av {len(klara)}</b> '
                   f'avgjorda lopp idag.</p>')

    html = f"""<section>
<div class="nu">{nu_text}</div>
<p class="kicker" style="margin-top:18px">Låtsaskassan · startade med {kr(config.BANKRULLE_START)}</p>
<h1>{kr(bank)}</h1>
<p class="lede"><b class="{"up" if diff >= 0 else "down"}">{krt(diff)}</b> sedan start</p>
{f'<p class="note">{kr(df[df.status == "öppen"].insats.sum())} ligger i spel som väntar på resultat och räknas in när de är klara.</p>' if oppna else ''}
{_pengar_html(rattade)}
{vecka_html}
{_kurva(df) if not df.empty else ''}
{favtext}
{_snabbkvitto_html("data", kort=True)}
{_sparr_html("data")}
<div class="figur"><h3>Så tänker boten – i fyra steg</h3><ol class="steg">
<li><b>Räknar chans:</b> för varje häst räknar boten ut hur stor chans den har att vinna, utifrån form, kusk, spår, tider m.m.</li>
<li><b>Jämför med oddset:</b> oddset visar vad alla andra spelare tror. Odds 5,00 betyder att folket tror på ungefär 20 %.</li>
<li><b>Letar fel i oddset:</b> tror boten mer på hästen än oddset gör – minst {config.MIN_OVERVARDE*100:.0f} % mer värt – är hästen för billig. Då spelar den.</li>
<li><b>Rättar sig själv:</b> efter loppet räknar den vinst och förlust, och varje dag lär den om sig på gårdagens lopp. En ny modell tas bara i bruk om den inte gissar sämre än den gamla.</li>
</ol></div>
<a class="knapp" href="utveckling.html">Se hela utvecklingen →</a>
</section>
<section><h2>Snart start</h2>
<p class="note">Botens nästa beslut. Den spelar bara när ATG:s odds är minst {config.MIN_OVERVARDE*100:.0f} % bättre än chansen motiverar.</p>
<div class="cards">{lopp_html}{sys_html}</div>
<a class="knapp" href="lopp.html">Alla lopp idag med startlistor →</a></section>
<section><h2>Dagens spel – vinst och förlust</h2><p class="note">Varje spel visar vad boten vann eller förlorade. VANN = vinsten efter att insatsen dragits av. FÖRLUST = insatsen som gick förlorad.</p>{dagens}</section>
<section><p class="note">Allt är låtsaspengar. Först efter ca 200 avgjorda spel går det att säga om boten är bra.</p></section>""".replace(",", ",")
    return skal("ATG-boten", "index.html", uppdaterad, html)


# ---------------- Bygg alla sidor ----------------
def bygg(data_dir="data", ut="docs/index.html"):
    from motor import nu as _nu
    mapp = Path(ut).parent
    mapp.mkdir(parents=True, exist_ok=True)
    kassa = Papperskassa(data_dir)
    df = kassa.df.copy()
    bank = kassa.bankrulle()
    las = lambda f: json.loads((Path(data_dir) / f).read_text(encoding="utf-8")) if (Path(data_dir) / f).exists() else {}
    status, program, vecka = las("idag.json"), las("program.json"), las("vecka.json")
    rf = Path("models/rapport.json")
    rapport = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    import arena
    arena_df, arena_gissn = arena.las(data_dir), arena.gissning(data_dir)
    nu = _nu()
    uppd = status.get("senast", nu.strftime("%Y-%m-%d %H:%M"))
    if program.get("datum") != nu.date().isoformat():
        program = {}
    sidor = {
        "index.html": sida_oversikt(df, bank, status, program, nu, uppd),
        "kupong.html": sida_kupong(df, las("kupong.json"), nu, uppd),
        "lopp.html": sida_lopp(program, uppd),
        "vecka.html": sida_vecka(vecka, vecka.get("skapad", uppd)),
        "hastar.html": sida_register(uppd),
        "arena.html": sida_arena(arena_df, arena_gissn, uppd),
        "utveckling.html": sida_utveckling(df, data_dir, rapport, uppd),
        "hjalp.html": sida_hjalp(uppd),
    }
    for namn, html in sidor.items():
        (mapp / namn).write_text(html, encoding="utf-8")
    manifest = mapp / "manifest.json"
    if not manifest.exists():
        manifest.write_text(json.dumps({"name": "ATG-boten", "short_name": "ATG-boten", "start_url": ".",
                                        "display": "standalone", "background_color": "#f1f4ef",
                                        "theme_color": "#16261d",
                                        "icons": [{"src": "ikon.png", "sizes": "512x512", "type": "image/png"}]}),
                            encoding="utf-8")
