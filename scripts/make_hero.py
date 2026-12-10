#!/usr/bin/env python3
"""Generates the animated hero banner (light + dark). Standard library only.

    python scripts/make_hero.py --out assets --name Divyansh

The banner is a forecast chart: a line of past values draws itself, then continues as an
orange forecast with an 80% band. The name sits next to it. The animation plays once and
is switched off for people who prefer reduced motion.
"""
import argparse
import math
import random
from pathlib import Path

W, H = 1200, 340
CX0, CX1 = 600, 1152            # chart x-range
Y_TOP, Y_BASE = 64, 276         # chart y-range (value axis maps into this)
N_HIST, N_FC = 56, 28
VMIN, VMAX = 25, 118

THEMES = {
    "light": dict(bg="#F3F5F4", border="#DDE4E3", ink="#12303A", soft="#5B6E75", grid="#E3E9E8",
                  hist="#12303A", accent="#E8590C", band="#F47230", band_op="0.20",
                  zone="#12303A", zone_op="0.045"),
    "dark": dict(bg="#0E1F26", border="#24424D", ink="#EAF2F1", soft="#8FA9AC", grid="#1A343E",
                 hist="#DCE9E8", accent="#FF8A4C", band="#FF8A4C", band_op="0.22",
                 zone="#FFFFFF", zone_op="0.035"),
}
DOW = [0.88, 0.90, 0.94, 1.00, 1.12, 1.30, 1.22]


def series():
    """Deterministic demo series: weekly rhythm, a gentle trend and a festival peak in each half."""
    rnd = random.Random(7)
    hist, fc = [], []
    for i in range(N_HIST):
        trend = 1 + 0.004 * i
        bump = 1 + 0.55 * math.exp(-(((i - 38) / 3.2) ** 2))
        hist.append(52 * trend * DOW[i % 7] * bump * (1 + rnd.gauss(0, 0.07)))
    for j in range(N_FC):
        i = N_HIST + j
        trend = 1 + 0.004 * i
        bump = 1 + 0.55 * math.exp(-(((j - 16) / 3.0) ** 2))
        fc.append(52 * trend * DOW[i % 7] * bump)
    return hist, fc


def build(theme: str, name: str, subtitle: str, line1: str, line2: str, tag: str) -> str:
    c = THEMES[theme]
    hist, fc = series()
    step = (CX1 - CX0) / (N_HIST + N_FC - 1)
    X = lambda i: CX0 + i * step
    Y = lambda v: Y_BASE - (v - VMIN) / (VMAX - VMIN) * (Y_BASE - Y_TOP)

    hist_pts = [(X(i), Y(v)) for i, v in enumerate(hist)]
    x_today, y_today = hist_pts[-1]
    fc_pts = [(x_today, y_today)] + [(X(N_HIST + j), Y(v)) for j, v in enumerate(fc)]
    half = [4 + 0.55 * j for j in range(N_FC)]
    up = [(X(N_HIST + j), Y(v + half[j])) for j, v in enumerate(fc)]
    lo = [(X(N_HIST + j), Y(v - half[j])) for j, v in enumerate(fc)]
    band = [(x_today, y_today)] + up + lo[::-1]

    path = lambda pts: "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    poly = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    pk = max(range(N_FC), key=lambda j: fc[j])
    px, py = X(N_HIST + pk), Y(fc[pk])
    grid = "".join(f'<line x1="{CX0}" x2="{CX1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="g"/>' for v in (50, 75, 100))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">{name}: data science and AI</title>
<desc id="d">An animated chart. A dark line of past values draws across the page, then continues as an orange forecast with a shaded uncertainty band.</desc>
<style>
text{{font-family:'Avenir Next','Segoe UI','Helvetica Neue',Arial,sans-serif}}
.g{{stroke:{c['grid']};stroke-width:1}}
.h{{fill:none;stroke:{c['hist']};stroke-width:2.4;stroke-linejoin:round;animation:draw 2.4s cubic-bezier(.3,.6,.3,1) .3s backwards}}
.f{{fill:none;stroke:{c['accent']};stroke-width:3.2;stroke-linejoin:round;animation:draw 1.5s ease-out 2.8s backwards}}
.b{{animation:fade .9s ease-out 2.9s backwards}}
.t{{animation:fade .6s ease-out 2.6s backwards}}
.l{{animation:fade .6s ease-out 3.9s backwards}}
@keyframes draw{{from{{stroke-dasharray:1;stroke-dashoffset:1}}to{{stroke-dasharray:1;stroke-dashoffset:0}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.h,.f,.b,.t,.l{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="{c['bg']}" stroke="{c['border']}"/>

<text x="56" y="142" font-size="68" font-weight="800" letter-spacing="-2.5" fill="{c['ink']}">{name}</text>
<text x="58" y="186" font-size="24" font-weight="600" fill="{c['accent']}">{subtitle}</text>
<text x="58" y="234" font-size="19" fill="{c['ink']}">{line1}</text>
<text x="58" y="260" font-size="19" fill="{c['ink']}">{line2}</text>
<text x="58" y="312" font-size="14" fill="{c['soft']}">{tag}</text>

{grid}
<line x1="{CX0}" x2="{CX1}" y1="{Y_BASE + 12}" y2="{Y_BASE + 12}" class="g"/>
<g class="t">
  <rect x="{x_today:.1f}" y="40" width="{CX1 + 12 - x_today:.1f}" height="{Y_BASE - 40 + 12}" fill="{c['zone']}" fill-opacity="{c['zone_op']}"/>
  <line x1="{x_today:.1f}" x2="{x_today:.1f}" y1="40" y2="{Y_BASE + 12}" stroke="{c['soft']}" stroke-width="1" stroke-dasharray="3 4"/>
  <text x="{x_today + 10:.1f}" y="58" font-size="12" fill="{c['soft']}">next 28 days</text>
  <text x="{x_today:.1f}" y="{Y_BASE + 32}" font-size="12" text-anchor="middle" fill="{c['soft']}">today</text>
</g>
<polygon class="b" points="{poly(band)}" fill="{c['band']}" fill-opacity="{c['band_op']}"/>
<path class="h" pathLength="1" d="{path(hist_pts)}"/>
<path class="f" pathLength="1" d="{path(fc_pts)}"/>
<g class="t"><circle cx="{x_today:.1f}" cy="{y_today:.1f}" r="5" fill="{c['accent']}" stroke="{c['bg']}" stroke-width="2"/></g>
<g class="l">
  <circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{c['accent']}"/>
  <text x="{px:.1f}" y="{py - 14:.1f}" font-size="12" font-weight="700" text-anchor="middle" fill="{c['accent']}">festive peak</text>
</g>
<g font-size="12" fill="{c['soft']}">
  <line x1="{CX0}" x2="{CX0 + 22}" y1="{H - 20}" y2="{H - 20}" stroke="{c['hist']}" stroke-width="2.4"/><text x="{CX0 + 30}" y="{H - 16}">actual</text>
  <line x1="{CX0 + 96}" x2="{CX0 + 118}" y1="{H - 20}" y2="{H - 20}" stroke="{c['accent']}" stroke-width="3"/><text x="{CX0 + 126}" y="{H - 16}">forecast</text>
  <rect x="{CX0 + 208}" y="{H - 26}" width="22" height="12" fill="{c['band']}" fill-opacity="0.3"/><text x="{CX0 + 238}" y="{H - 16}">80% range</text>
</g>
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets")
    ap.add_argument("--name", default="Divyansh")
    ap.add_argument("--subtitle", default="Data Science &amp; AI")
    ap.add_argument("--line1", default="I build forecasting systems,")
    ap.add_argument("--line2", default="and the apps that put them to work.")
    ap.add_argument("--tag", default="BSc Data Science &amp; AI, Christ University, class of 2027")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out / f"hero-{theme}.svg").write_text(build(theme, a.name, a.subtitle, a.line1, a.line2, a.tag), encoding="utf-8")
        print("wrote", out / f"hero-{theme}.svg")


if __name__ == "__main__":
    main()
