"""Render the last year of contributions as an isometric lime skyline (static, lightweight SVG).

Usage: GH_TOKEN=... python scripts/skyline.py <user> <out.svg>
"""
import json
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
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""

req = urllib.request.Request(
    'https://api.github.com/graphql',
    data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
    headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
)
cal = json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']
weeks = cal['weeks']
total = cal['totalContributions']

LIME = (88, 166, 255)
LOW = (12, 45, 107)
BG = '#0d1117'
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Courier New',monospace"
SANS = "'Inter','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"

W, H = 1200, 500
U = (17.6, 2.6)     # one week step
V = (-9.5, 7.4)     # one day step
OX, OY = 150, 290   # grid origin (top-left corner of week 0, day 0)
MAXH = 125
GAP = 0.18

counts = [d['contributionCount'] for wk in weeks for d in wk['contributionDays']]
peak = max(counts) or 1


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hexc(c, k=1.0):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(v * k))) for v in c)


def pt(w, d, h=0.0):
    return (OX + w * U[0] + d * V[0], OY + w * U[1] + d * V[1] - h)


def poly(points, fill, extra=''):
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)
    return f'<polygon points="{p}" fill="{fill}"{extra}/>'


cells = []
for w, wk in enumerate(weeks):
    for d_i, day in enumerate(wk['contributionDays']):
        # GitHub weeks start on Sunday; contributionDays may be partial for the first/last week
        d = date.fromisoformat(day['date']).isoweekday() % 7
        cells.append((w, d, day['contributionCount'], day['date']))

# painter's order: back (small w+d) to front
cells.sort(key=lambda c: (c[0] + c[1], c[0]))

shapes = []
today = max(c[3] for c in cells)
for w, d, n, iso in cells:
    a, b = w + GAP / 2, d + GAP / 2
    s = 1 - GAP
    p0 = pt(a, b)
    p1 = pt(a + s, b)
    p2 = pt(a + s, b + s)
    p3 = pt(a, b + s)
    if n == 0:
        shapes.append(poly([p0, p1, p2, p3], '#161b22', ' stroke="#21262d" stroke-width=".6"'))
        continue
    t = (n / peak) ** 0.45
    h = 4 + MAXH * t
    top = mix(LOW, LIME, 0.5 + 0.5 * t)
    up = lambda p: (p[0], p[1] - h)
    # right face (along U, at the b+s edge) and left face (along V, at the a+s edge)
    shapes.append(poly([up(p3), up(p2), p2, p3], hexc(top, 0.55)))
    shapes.append(poly([up(p1), up(p2), p2, p1], hexc(top, 0.38)))
    extra = ' class="hot"' if iso == today else ''
    shapes.append(poly([up(p0), up(p1), up(p2), up(p3)], hexc(top), extra))

# month labels along the front (day 6) edge
months = ''
seen = set()
for w, wk in enumerate(weeks):
    first = wk['contributionDays'][0]['date']
    m = first[:7]
    if m not in seen and first[8:10] <= '07':
        seen.add(m)
        x, y = pt(w + 0.1, -0.9)
        name = date.fromisoformat(first).strftime('%b').upper()
        months += f'<text x="{x:.0f}" y="{y:.0f}" class="m">{name}</text>'

busiest = max(cells, key=lambda c: c[2])
legend = ''
for i, t in enumerate([0.15, 0.4, 0.65, 1.0]):
    legend += f'<rect x="{W - 150 + i * 22}" y="38" width="16" height="16" rx="3" fill="{hexc(mix(LOW, LIME, 0.5 + 0.5 * t))}"/>'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} GitHub contributions in the last year, drawn as an isometric skyline">
<defs>
  <radialGradient id="aur" cx=".55" cy=".55" r=".6"><stop offset="0" stop-color="#58a6ff" stop-opacity=".10"/><stop offset="1" stop-color="#58a6ff" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .t{{font-family:{MONO};font-size:12px;letter-spacing:.22em;fill:#8b949e}}
  .m{{font-family:{MONO};font-size:10px;letter-spacing:.12em;fill:#6e7681}}
  .hot{{animation:hot 1.8s ease-in-out infinite}}
  @keyframes hot{{50%{{fill:#cae8ff}}}}
</style>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="{BG}" stroke="#30363d"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="url(#aur)"/>
<text x="40" y="50" class="t"><tspan fill="#58a6ff">SYS://SKYLINE</tspan>  ·  @{USER.upper()}  ·  LAST 12 MONTHS</text>
<text x="40" y="104" font-family="{SANS}" font-size="44" font-weight="800" letter-spacing="-1.5" fill="#e6edf3">{total:,}<tspan font-size="16" font-weight="600" fill="#8b949e" letter-spacing="0">  contributions</tspan></text>
<text x="40" y="130" class="m">PEAK DAY · {busiest[2]} ON {date.fromisoformat(busiest[3]).strftime('%d %b %Y').upper()}</text>
{months}
<g>
{chr(10).join(shapes)}
</g>
<text x="{W - 194}" y="50" class="m">LESS</text>
{legend}
<text x="{W - 54}" y="50" class="m">MORE</text>
<g stroke="#58a6ff" stroke-opacity=".7" stroke-width="2" fill="none">
  <path d="M12 30V12H30"/><path d="M{W-30} 12H{W-12}V30"/><path d="M12 {H-30}V{H-12}H30"/><path d="M{W-30} {H-12}H{W-12}V{H-30}"/>
</g>
</svg>
'''
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(svg)
print('wrote', OUT, 'cells', len(cells), 'total', total, 'peak', peak, 'bytes', len(svg))
