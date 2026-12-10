#!/usr/bin/env python3
"""Draws "my commits, forecast": a year of GitHub activity turned into a 28-day forecast.

Standard library only. Two ways to run it:

    GITHUB_TOKEN=... python scripts/forecast_contributions.py --user YOUR_NAME --out assets
    python scripts/forecast_contributions.py --demo --out assets        # synthetic sample data

Method (deliberately simple, and backtested so the numbers are honest):
  * forecast for a day = average of the same weekday over the previous 8 weeks
  * the 80% range comes from the model's own past errors: forecasts are replayed from
    every week of the last year and the residuals are turned into quantiles
  * the headline 28-day total uses the residuals of 28-day totals, not summed daily ranges
"""
import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path

HORIZON = 28
WEEKS = 8
HIST_SHOWN = 84
MIN_ORIGINS = 8          # weekly replays needed before a range is shown

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

THEMES = {
    "light": dict(bg="#F3F5F4", border="#DDE4E3", ink="#12303A", soft="#5B6E75", grid="#E3E9E8",
                  hist="#12303A", accent="#E8590C", band="#F47230"),
    "dark": dict(bg="#0E1F26", border="#24424D", ink="#EAF2F1", soft="#8FA9AC", grid="#1A343E",
                 hist="#DCE9E8", accent="#FF8A4C", band="#FF8A4C"),
}


# ----------------------------------------------------------------------------- data
def parse_calendar(payload: dict):
    """GraphQL response -> list of (date, count) sorted by date."""
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise SystemExit(f"GitHub returned no user data: {json.dumps(payload)[:300]}")
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(dt.date.fromisoformat(d["date"]), int(d["contributionCount"]))
            for w in weeks for d in w["contributionDays"]]
    return sorted(days)


def fetch_days(user: str, token: str, today: dt.date):
    start = today - dt.timedelta(days=364)
    body = json.dumps({"query": QUERY, "variables": {
        "login": user, "from": f"{start}T00:00:00Z", "to": f"{today}T23:59:59Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-forecast"})
    with urllib.request.urlopen(req, timeout=30) as r:
        days = parse_calendar(json.load(r))
    return [(d, n) for d, n in days if d <= today]


def demo_days(today: dt.date):
    rnd = random.Random(11)
    weekly = [1.3, 1.5, 1.4, 1.2, 1.0, 0.5, 0.6]
    out = []
    for i in range(365):
        d = today - dt.timedelta(days=364 - i)
        burst = 2.2 if (i // 21) % 4 == 3 else 1.0
        n = max(0, round(rnd.gauss(2.6 * weekly[d.weekday()] * burst, 1.6)))
        out.append((d, n))
    return out


# ------------------------------------------------------------------------ forecasting
def weekday_mean(counts, dates, origin: int, weekday: int) -> float:
    vals = [counts[k] for k in range(max(0, origin - 7 * WEEKS), origin) if dates[k].weekday() == weekday]
    return sum(vals) / len(vals) if vals else 0.0


def predict(counts, dates, origin: int, start_date: dt.date):
    return [weekday_mean(counts, dates, origin, (start_date + dt.timedelta(days=h)).weekday())
            for h in range(HORIZON)]


def quantile(xs, q):
    xs = sorted(xs)
    if not xs:
        return 0.0
    pos = q * (len(xs) - 1)
    lo, hi = int(pos), min(int(pos) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def backtest(counts, dates):
    """Replay the forecast from every week; collect residuals and compare with a flat average."""
    n = len(counts)
    day_res, tot_res = [], []
    mae_m, mae_f, k = 0.0, 0.0, 0
    for o in range(WEEKS * 7, n - HORIZON + 1, 7):
        pred = predict(counts, dates, o, dates[o])
        act = counts[o:o + HORIZON]
        flat = sum(counts[o - 28:o]) / 28
        day_res += [a - p for a, p in zip(act, pred)]
        tot_res.append(sum(act) - sum(pred))
        mae_m += sum(abs(a - p) for a, p in zip(act, pred))
        mae_f += sum(abs(a - flat) for a in act)
        k += HORIZON
    return dict(day_q=(quantile(day_res, .10), quantile(day_res, .90)),
                tot_q=(quantile(tot_res, .10), quantile(tot_res, .90)),
                mae_model=mae_m / k if k else None, mae_flat=mae_f / k if k else None, origins=len(tot_res))


# ---------------------------------------------------------------------------- drawing
def fmt_date(d: dt.date) -> str:
    return f"{d.strftime('%b')} {d.day}"


def render(theme, hist_dates, hist_counts, fc_dates, pred, bt, demo):
    c = THEMES[theme]
    W, H = 1200, 330
    x0, x1, base, top = 56, 1144, 262, 132
    nb = HIST_SHOWN + HORIZON
    step = (x1 - x0) / nb
    bw = step * 0.62
    enough = bt["origins"] >= MIN_ORIGINS          # too few replays -> no honest range yet
    lo_q, hi_q = bt["day_q"] if enough else (0.0, 0.0)
    lows = [max(0.0, p + lo_q) for p in pred]
    highs = [p + hi_q for p in pred]
    vmax = max(4.0, max(hist_counts[-HIST_SHOWN:] + highs))
    sy = (base - top) / vmax
    total = sum(pred)
    # the headline range always contains the forecast itself
    t_lo = min(total, max(0.0, total + bt["tot_q"][0])) if enough else total
    t_hi = max(total, total + bt["tot_q"][1]) if enough else total
    range_txt = f"80% range: {t_lo:.0f} to {t_hi:.0f}" if enough else "range appears after about 8 weeks of history"

    parts = []
    for tick in range(0, int(vmax) + 1, max(1, int(vmax // 3) or 1)):
        y = base - tick * sy
        parts.append(f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{c["grid"]}"/>'
                     f'<text x="{x0 - 10}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{c["soft"]}">{tick}</text>')

    for i, (d, n) in enumerate(zip(hist_dates[-HIST_SHOWN:], hist_counts[-HIST_SHOWN:])):
        h = max(n * sy, 1.5)
        parts.append(f'<rect class="bar" style="animation-delay:{i * 0.012:.3f}s" x="{x0 + i * step:.1f}" y="{base - h:.1f}" '
                     f'width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="{c["hist"]}" fill-opacity="{0.9 if n else 0.28}">'
                     f'<title>{d:%a %d %b}: {n} contributions</title></rect>')
    xt = x0 + HIST_SHOWN * step - (step - bw) / 2 - 1
    parts.append(f'<line x1="{xt:.1f}" x2="{xt:.1f}" y1="{top - 26}" y2="{base + 8}" stroke="{c["soft"]}" stroke-dasharray="3 4"/>')
    for j, (d, p) in enumerate(zip(fc_dates, pred)):
        i = HIST_SHOWN + j
        cx = x0 + i * step + bw / 2
        h = max(p * sy, 1.5)
        delay = 1.3 + j * 0.02
        parts.append(f'<rect class="bar" style="animation-delay:{delay:.3f}s" x="{x0 + i * step:.1f}" y="{base - h:.1f}" '
                     f'width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="{c["accent"]}"><title>{d:%a %d %b}: about {p:.1f} '
                     f'(80% range {lows[j]:.0f} to {highs[j]:.0f})</title></rect>')
        if enough:
            parts.append(f'<g class="wh" style="animation-delay:{delay + .3:.3f}s" stroke="{c["band"]}" stroke-width="1.3" stroke-opacity="0.7">'
                         f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{base - lows[j] * sy:.1f}" y2="{base - highs[j] * sy:.1f}"/>'
                         f'<line x1="{cx - 2.6:.1f}" x2="{cx + 2.6:.1f}" y1="{base - highs[j] * sy:.1f}" y2="{base - highs[j] * sy:.1f}"/></g>')

    labels = [(x0, fmt_date(hist_dates[-HIST_SHOWN]), "start"), (xt, "today", "middle"),
              (x1 - 4, fmt_date(fc_dates[-1]), "end")]
    for x, txt, anchor in labels:
        parts.append(f'<text x="{x:.1f}" y="{base + 24}" font-size="12" text-anchor="{anchor}" fill="{c["soft"]}">{txt}</text>')

    if enough and bt["mae_model"] is not None and bt["mae_flat"]:
        better = 1 - bt["mae_model"] / bt["mae_flat"]
        foot = (f'Replayed from {bt["origins"]} past weeks: average error {bt["mae_model"]:.2f} commits a day, '
                f'{abs(better):.0%} {"lower" if better >= 0 else "higher"} than guessing a flat average ({bt["mae_flat"]:.2f}).')
    else:
        foot = "Not enough history yet to backtest. The forecast sharpens as activity builds up."
    if demo:
        foot = "Sample data until the first daily refresh. " + foot

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">My commits, forecast</title>
<desc id="d">Bars show daily GitHub contributions for the last twelve weeks. Orange bars with range marks show the forecast for the next 28 days: about {total:.0f} contributions{f", 80% range {t_lo:.0f} to {t_hi:.0f}" if enough else ""}.</desc>
<style>
text{{font-family:'Avenir Next','Segoe UI','Helvetica Neue',Arial,sans-serif}}
.bar{{transform-box:fill-box;transform-origin:50% 100%;animation:grow .5s ease-out backwards}}
.wh{{animation:fade .4s ease-out backwards}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.bar,.wh{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="{c['bg']}" stroke="{c['border']}"/>
<text x="56" y="62" font-size="30" font-weight="800" letter-spacing="-0.8" fill="{c['ink']}">My commits, forecast</text>
<text x="56" y="90" font-size="15" fill="{c['soft']}">Same-weekday average of the last {WEEKS} weeks, refreshed every day by a GitHub Action</text>
<text x="1144" y="56" font-size="13" text-anchor="end" fill="{c['soft']}">expected in the next 28 days</text>
<text x="1144" y="92" font-size="34" font-weight="800" text-anchor="end" letter-spacing="-1" fill="{c['accent']}">about {total:.0f}</text>
<text x="1144" y="112" font-size="13" text-anchor="end" fill="{c['soft']}">{range_txt}</text>
{chr(10).join(parts)}
<text x="56" y="{H - 14}" font-size="12" fill="{c['soft']}">{foot}</text>
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user")
    ap.add_argument("--out", default="assets")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()
    if a.demo:
        days = demo_days(today)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not (a.user and token):
            raise SystemExit("Need --user and a GITHUB_TOKEN in the environment (or use --demo).")
        days = fetch_days(a.user, token, today)
    dates = [d for d, _ in days]
    counts = [n for _, n in days]
    if len(counts) < HIST_SHOWN:
        pad = HIST_SHOWN - len(counts)
        first = dates[0] if dates else today
        dates = [first - dt.timedelta(days=pad - i) for i in range(pad)] + dates
        counts = [0] * pad + counts
    fc_start = dates[-1] + dt.timedelta(days=1)
    fc_dates = [fc_start + dt.timedelta(days=h) for h in range(HORIZON)]
    pred = predict(counts, dates, len(counts), fc_start)
    bt = backtest(counts, dates)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"commit-forecast-{theme}.svg"
        p.write_text(render(theme, dates, counts, fc_dates, pred, bt, a.demo), encoding="utf-8")
        print("wrote", p)
    print(f"next 28 days: about {sum(pred):.0f}; backtest origins: {bt['origins']} "
          f"({'range shown' if bt['origins'] >= MIN_ORIGINS else 'too few for a range'})")


if __name__ == "__main__":
    main()
