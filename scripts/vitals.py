"""Render recent contributions as a heart-monitor (ECG) trace with streak readouts.

Usage: GH_TOKEN=... python scripts/vitals.py <user> <out.svg>
One beat per day: the spike height follows that day's contributions.
"""
import json
import math
import os
import sys
import urllib.request
from datetime import date

USER, OUT = sys.argv[1], sys.argv[2]
TOKEN = os.environ['GH_TOKEN']

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""
req = urllib.request.Request(
    'https://api.github.com/graphql',
    data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
    headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
)
weeks = json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
days = [(d['date'], d['contributionCount']) for w in weeks for d in w['contributionDays']]
days.sort()

# ---- readouts (whole year)
counts = [c for _, c in days]
longest = run = 0
for c in counts:
    run = run + 1 if c else 0
    longest = max(longest, run)
current = 0
for i, c in enumerate(reversed(counts)):
    if c:
        current += 1
    elif i == 0:
        continue  # today with no commits yet does not break the streak
    else:
        break
active = sum(1 for c in counts if c)
by_wd = [0] * 7
for iso, c in days:
    by_wd[date.fromisoformat(iso).weekday()] += c
best_wd = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'][max(range(7), key=lambda i: by_wd[i])]

# ---- trace (last 120 days)
N = 120
recent = days[-N:]
peak = max((c for _, c in recent), default=1) or 1
LIME, BG = '#c8ff00', '#0d1117'
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Courier New',monospace"
SANS = "'Inter','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
W, H = 1200, 300
X0, X1 = 40, 820
BASE = 190
AMP = 104
step = (X1 - X0) / N

pts = [(X0, BASE)]
for i, (_, c) in enumerate(recent):
    x = X0 + i * step
    if c == 0:
        pts.append((x + step, BASE))
        continue
    a = AMP * math.sqrt(c / peak)
    pts += [
        (x + step * 0.30, BASE),
        (x + step * 0.38, BASE + a * 0.10),   # Q
        (x + step * 0.50, BASE - a),          # R
        (x + step * 0.62, BASE + a * 0.28),   # S
        (x + step * 0.72, BASE),
        (x + step, BASE),
    ]
d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

grid = ''.join(f'<path d="M{x:.0f} 80V{H-40}" stroke="#ffffff" stroke-opacity="{.07 if k % 5 == 0 else .025}"/>'
               for k, x in enumerate(range(X0, X1 + 1, 26)))
grid += ''.join(f'<path d="M{X0} {y}H{X1}" stroke="#ffffff" stroke-opacity="{.07 if k % 5 == 0 else .025}"/>'
                for k, y in enumerate(range(80, H - 39, 22)))

first = date.fromisoformat(recent[0][0]).strftime('%d %b').upper()
last = date.fromisoformat(recent[-1][0]).strftime('%d %b').upper()


def readout(y, label, value, unit, hi=False):
    return (f'<text x="870" y="{y}" class="m">{label}</text>'
            f'<text x="870" y="{y + 34}" font-family="{SANS}" font-size="30" font-weight="800" letter-spacing="-1" fill="{LIME if hi else "#e6edf3"}">{value}'
            f'<tspan font-size="13" font-weight="600" fill="#8b949e" letter-spacing="0"> {unit}</tspan></text>')


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Contribution vitals: current streak {current} days, longest streak {longest} days, {active} active days in the last year">
<defs>
  <linearGradient id="fadeL" x1="0" x2="1"><stop offset="0" stop-color="{LIME}" stop-opacity=".15"/><stop offset=".85" stop-color="{LIME}" stop-opacity=".9"/><stop offset="1" stop-color="#f4ffc2"/></linearGradient>
  <radialGradient id="aur" cx=".35" cy=".6" r=".6"><stop offset="0" stop-color="{LIME}" stop-opacity=".08"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .t{{font-family:{MONO};font-size:12px;letter-spacing:.22em;fill:#8b949e}}
  .m{{font-family:{MONO};font-size:10.5px;letter-spacing:.16em;fill:#8b949e}}
  .trace{{stroke-dasharray:{length:.0f};stroke-dashoffset:{length:.0f};animation:draw 3s cubic-bezier(.4,0,.2,1) forwards}}
  @keyframes draw{{to{{stroke-dashoffset:0}}}}
  .blink{{animation:blink 1.1s ease-in-out infinite}} @keyframes blink{{50%{{opacity:.2}}}}
</style>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="{BG}" stroke="#30363d"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="url(#aur)"/>
<text x="40" y="50" class="t"><tspan fill="{LIME}">SYS://VITALS</tspan>  ·  COMMIT RHYTHM  ·  LAST {N} DAYS</text>
<text x="{X1}" y="50" text-anchor="end" class="t"><tspan fill="{LIME}" class="blink">●</tspan>  LIVE</text>
{grid}
<path d="{d}" fill="none" stroke="{LIME}" stroke-opacity=".18" stroke-width="5" stroke-linejoin="round"/>
<path class="trace" d="{d}" fill="none" stroke="url(#fadeL)" stroke-width="2" stroke-linejoin="round"/>
<circle r="4" fill="#f4ffc2"><animateMotion dur="9s" repeatCount="indefinite" path="{d}"/></circle>
<text x="{X0}" y="{H-20}" class="m">{first}</text>
<text x="{X1}" y="{H-20}" text-anchor="end" class="m">{last} · TODAY</text>
<path d="M846 80V{H-40}" stroke="#30363d"/>
{readout(92, 'CURRENT STREAK', current, 'days', hi=True)}
{readout(152, 'LONGEST STREAK', longest, 'days')}
{readout(212, 'ACTIVE DAYS · 1Y', active, 'days')}
<text x="1040" y="92" class="m">PEAK WEEKDAY</text>
<text x="1040" y="126" font-family="{SANS}" font-size="30" font-weight="800" letter-spacing="-1" fill="#e6edf3">{best_wd}</text>
<text x="1040" y="152" class="m">BEST DAY · 1Y</text>
<text x="1040" y="186" font-family="{SANS}" font-size="30" font-weight="800" letter-spacing="-1" fill="#e6edf3">{max(counts)}<tspan font-size="13" font-weight="600" fill="#8b949e" letter-spacing="0"> commits</tspan></text>
<g stroke="{LIME}" stroke-opacity=".7" stroke-width="2" fill="none">
  <path d="M12 30V12H30"/><path d="M{W-30} 12H{W-12}V30"/><path d="M12 {H-30}V{H-12}H30"/><path d="M{W-30} {H-12}H{W-12}V{H-30}"/>
</g>
</svg>
'''
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(svg)
print('wrote', OUT, dict(current=current, longest=longest, active=active, best=best_wd, bytes=len(svg)))
