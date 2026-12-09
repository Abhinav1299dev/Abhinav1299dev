"""Render a lime-on-black GitHub stats card (matches abhinavyadav.com.np).

Usage: GH_TOKEN=... python scripts/stats.py <user> <out.svg>
Only public data is used; private repositories are excluded.
"""
import json
import os
import sys
import urllib.request

USER, OUT = sys.argv[1], sys.argv[2]
TOKEN = os.environ['GH_TOKEN']

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
    pullRequests { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}"""

req = urllib.request.Request(
    'https://api.github.com/graphql',
    data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
    headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json'},
)
u = json.load(urllib.request.urlopen(req))['data']['user']

repos = u['repositories']['nodes']
stars = sum(r['stargazerCount'] for r in repos)
langs = {}
for r in repos:
    for e in r['languages']['edges']:
        langs[e['node']['name']] = langs.get(e['node']['name'], 0) + e['size']
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]

stats = [
    (u['contributionsCollection']['contributionCalendar']['totalContributions'], 'contribs · 1y'),
    (u['contributionsCollection']['totalCommitContributions'], 'commits · 1y'),
    (u['repositories']['totalCount'], 'public repos'),
    (u['pullRequests']['totalCount'], 'pull requests'),
    (stars, 'stars earned'),
]

LIME, BG = '#c8ff00', '#0a0a0a'
SANS = "'Inter','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Courier New',monospace"
W, H = 1200, 260

cells = ''
for i, (v, label) in enumerate(stats):
    x = 40 + i * 130
    cells += f'''<g class="in" style="animation-delay:{.1 + i * .1:.1f}s">
  <text x="{x}" y="128" class="sans" font-size="42" font-weight="800" fill="{LIME if i == 0 else '#fff'}" letter-spacing="-1.5">{v:,}</text>
  <text x="{x}" y="152" class="mono" font-size="10" fill="#ffffff80" letter-spacing=".12em">{label.upper()}</text>
</g>'''

bar, legend, bx = '', '', 720
shades = [LIME, '#a3cc00', '#7a9900', '#526600', '#2e3a00']
x = bx
for i, (name, size) in enumerate(top):
    w = 440 * size / sum(s for _, s in top)
    bar += f'<rect class="grow" style="animation-delay:{.3 + i*.1:.1f}s" x="{x:.1f}" y="104" width="{max(w - 3, 2):.1f}" height="12" rx="3" fill="{shades[i]}"/>'
    x += w
    ly = 146 + (i // 3) * 24
    lx = bx + (i % 3) * 150
    legend += f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{shades[i]}"/><text x="{lx + 16}" y="{ly}" class="mono" font-size="12" fill="#ffffffcc">{name} <tspan fill="#ffffff66">{100 * size / total:.0f}%</tspan></text>'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub stats for {USER}">
<defs>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".04"/></pattern>
  <radialGradient id="aur" cx=".1" cy="0" r=".8"><stop offset="0" stop-color="{LIME}" stop-opacity=".14"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .mono{{font-family:{MONO}}} .sans{{font-family:{SANS}}}
  .in{{opacity:0;animation:in .8s cubic-bezier(.22,1,.36,1) forwards}}
  @keyframes in{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
  .grow{{transform-box:fill-box;transform-origin:left center;animation:grow 1.2s cubic-bezier(.22,1,.36,1) both}}
  @keyframes grow{{from{{transform:scaleX(0)}}}}
  .blink{{animation:blink 1.6s ease-in-out infinite}} @keyframes blink{{50%{{opacity:.25}}}}
</style>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="{BG}" stroke="#ffffff1f"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="url(#grid)"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="20" fill="url(#aur)"/>
<text x="40" y="52" class="mono" font-size="12" fill="{LIME}" letter-spacing=".24em">SYS://TELEMETRY  <tspan fill="#ffffff66">·  @{USER.upper()}</tspan></text>
<text x="{W-40}" y="52" text-anchor="end" class="mono" font-size="11" fill="#ffffff66" letter-spacing=".2em"><tspan fill="{LIME}" class="blink">●</tspan>  LIVE · AUTO-UPDATED</text>
<path d="M40 72H{W-40}" stroke="#ffffff14"/>
{cells}
<text x="{bx}" y="92" class="mono" font-size="10" fill="#ffffff80" letter-spacing=".12em">TOP LANGUAGES · PUBLIC REPOS</text>
{bar}
{legend}
<path d="M700 96V200" stroke="#ffffff14"/>
<g stroke="{LIME}" stroke-opacity=".7" stroke-width="2" fill="none">
  <path d="M12 30V12H30"/><path d="M{W-30} 12H{W-12}V30"/><path d="M12 {H-30}V{H-12}H30"/><path d="M{W-30} {H-12}H{W-12}V{H-30}"/>
</g>
</svg>
'''
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(svg)
print('wrote', OUT, stats, top)
