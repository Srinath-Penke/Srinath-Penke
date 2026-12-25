"""Redraws every profile card. Runs in GitHub Actions; see workflows/profile.yml.

GitHub supplies: photo, company, location, asteroids, repository cards, new languages, contributions.
Edit by hand: the block below. Saving it on main redraws the cards.
"""
import base64, datetime as dt, glob, json, math, os, random, re, subprocess, textwrap
from html import escape

# ---------- edit by hand ----------
LOGIN, NAME, ROLE = 'Srinath-Penke', 'Srinath Penke', 'SDE-2, Java'
CERT = 'AWS Solutions Architect – Associate'
STARTED = dt.date(2022, 10, 1)
PLATFORMS, CONNECTORS, MERGED_PRS = '~20', '7', '260+'
HIDDEN = {LOGIN, 'LeetCode'}  # public repositories that get no card or asteroid
BIO = ['I connect an analytics platform to cloud data warehouses: connectors, SQL', 'generation, OAuth sign-in, metadata and the public APIs on top. I own the', 'backend that turns warehouse semantic models into BI models.']
# language, % of my merged work commits that touch it, light colour, dark colour, what I use it for
MOONS = [('Java', 85, '#fb923c', '#9a3412', ['Warehouse connectors', 'OAuth sign-in', 'REST and gRPC services']),
         ('Groovy', 9, '#fde047', '#a16207', ['Gradle builds', 'Jenkins jobs']),
         ('Gherkin', 7, '#6ee7b7', '#047857', ['End-to-end API scenarios']),
         ('Protobuf', 6, '#c4b5fd', '#6d28d9', ['Metadata types', 'Service contracts']),
         ('SQL', 4, '#60a5fa', '#1d4ed8', ['Expected queries for each warehouse dialect']),
         ('YAML', 4, '#fda4af', '#be123c', ['OpenAPI specs', 'Semantic model samples'])]
EL = [('Languages', ['Java', 'SQL', 'Groovy', 'Gherkin']), ('Services', ['gRPC', 'Protocol Buffers', 'JAX-RS', 'OpenAPI']), ('Data', ['PostgreSQL', 'jOOQ', 'JDBC', 'HikariCP']),
      ('Security', ['OAuth 2.0', 'PKCE', 'Access control']), ('Testing', ['JUnit', 'Mockito', 'JaCoCo', 'Golden SQL tests']), ('Cloud + AI', ['AWS certified', 'Claude skills', 'MCP'])]
# file, title, text, up to four languages its commits touch most, years, picture, light colour, dark colour, short name
PLANETS = [('semantic-models', 'Semantic model import', ['Turns warehouse semantic views', 'into BI models: metadata type,', 'sync and a public REST API.'], ['Java', 'YAML', 'Groovy', 'Protobuf'], '2026', 'model', '#7dd3fc', '#0369a1', 'Semantic models'),
 ('oauth', 'OAuth 2.0 + PKCE', ['Password-free warehouse sign-in:', 'PKCE for Snowflake, Databricks;', 'OAuth for Redshift.'], ['Java', 'Gherkin', 'Protobuf', 'Groovy'], '2023–2026', 'lock', '#c4b5fd', '#6d28d9', 'OAuth + PKCE'),
 ('connectors', 'Seven connectors', ['SQL Server, Athena, SingleStore,', 'RDS, Aurora, AlloyDB and Db2:', 'SQL dialect, tests, rollout.'], ['Java', 'SQL', 'Gherkin', 'Protobuf'], '2022–2024', 'hub', '#6ee7b7', '#047857', 'Connectors'),
 ('private-network', 'Private-network access', ['One reusable proxy socket layer', 'that lets connectors reach', 'private-network warehouses.'], ['Java', 'Gherkin'], '2024', 'tunnel', '#fdba74', '#c2410c', 'Private network'),
 ('rest-apis', 'Public REST APIs', ['Contract-first endpoints for', 'calendars and semantic models,', 'with stable, typed errors.'], ['Java', 'YAML', 'Gherkin'], '2025–2026', 'api', '#fda4af', '#be123c', 'REST APIs')]

# ---------- data from GitHub; any failure stops here, before a card is touched ----------
def gh(*args): return json.loads(subprocess.run(['gh', 'api', *args], check=True, capture_output=True, text=True).stdout)
QUERY = '''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'''
calendar = gh('graphql', '-f', f'query={QUERY}', '-f', f'login={LOGIN}')['data']['user']['contributionsCollection']['contributionCalendar']
user = gh(f'users/{LOGIN}')
public = [r for r in gh(f'users/{LOGIN}/repos?per_page=100&sort=pushed') if r['name'] not in HIDDEN and not (r['private'] or r['fork'] or r['archived'])]
repos = [r for r in public if r['size']]  # size 0 = empty: an asteroid, but no card yet
AV = 'data:image/jpeg;base64,' + base64.b64encode(subprocess.run(['curl', '-sfL', '-m', '30', f'https://github.com/{LOGIN}.png?size=160'], check=True, capture_output=True).stdout).decode()
EL[0][1].extend(sorted({r['language'] for r in repos if r['language'] and len(r['language']) < 12} - set(EL[0][1]))[:1])  # one more fits the card
today = dt.date.fromisoformat(calendar['weeks'][-1]['contributionDays'][-1]['date'])

# ---------- drawing ----------
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
GOLD = '#ffd27a'
S = 'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
GLYPH = {  # own simple drawings in a 24-unit box, not vendor logos
 'Java': f'<g {S}><path d="M-7 -2H5V3C5 7 2 8 -1 8C-4 8 -7 7 -7 3ZM5 -1H7C10 -1 10 4 5 4M-3 -9C-5 -7 -1 -7 -3 -5M1 -9C-1 -7 3 -7 1 -5"/></g>',
 'Groovy': f'<g {S}><path d="M0 -9L2.6 -3.2L9 -2.6L4.2 1.6L5.6 8L0 4.6L-5.6 8L-4.2 1.6L-9 -2.6L-2.6 -3.2Z"/></g>',
 'Gherkin': f'<g {S}><path d="M-8 -5L-6 -3L-3 -7M-8 4L-6 6L-3 2M1 -5H8M1 4H8"/></g>',
 'Protobuf': f'<g {S}><path d="M-4 -8C-8 -8 -5 0 -9 0C-5 0 -8 8 -4 8M4 -8C8 -8 5 0 9 0C5 0 8 8 4 8M0 -3H.1M0 3H.1"/></g>',
 'SQL': f'<g {S}><ellipse cy="-6" rx="7" ry="3"/><path d="M-7 -6V6C-7 10 7 10 7 6V-6M-7 0C-7 4 7 4 7 0"/></g>',
 'YAML': f'<g {S}><path d="M-8 -6H2M-4 0H8M-4 6H5"/></g>',
 'model': f'<g {S}><path d="M-9 8H9M-6 8V2M0 8V-3M6 8V-8"/></g>',
 'lock': f'<g {S}><rect x="-7" y="-1" width="14" height="10" rx="2"/><path d="M-4 -1V-4A4 4 0 0 1 4 -4V-1M0 3V5"/></g>',
 'hub': f'<g {S}><circle r="3"/><path d="M0 -3V-8M3 1L8 4M-3 1L-8 4"/><path d="M0 -9H.1M9 5H9.1M-9 5H-8.9" stroke-width="4.5"/></g>',
 'tunnel': f'<g {S}><path d="M-9 -6V6M9 -6V6M-5 0H5M2 -3L5 0L2 3"/></g>',
 'api': f'<g {S}><path d="M-5 -5L-9 0L-5 5M5 -5L9 0L5 5M2 -7L-2 7"/></g>'}
LIGHT = {m[0]: m[2] for m in MOONS}
ROCK = '<path d="M-7 -3L-2 -7L5 -5L8 1L4 6L-3 7L-8 2Z" fill="#8b8f9e" stroke="#c9cede" stroke-width="1"/><circle cx="-1" cy="-1" r="1.7" fill="#5d6172"/><circle cx="3" cy="3" r="1.1" fill="#5d6172"/>'
def grad(i, a, b): return f'<radialGradient id="{i}" cx="35%" cy="28%" r="80%"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
def clip(t, n): return t if len(t) <= n else t[:n-1] + '…'
def stars(w, h, seed, k):
    r = random.Random(seed)
    return ''.join(f'<circle cx="{r.uniform(6,w-6):.0f}" cy="{r.uniform(6,h-6):.0f}" r="{r.choice([.7,.9,1.2])}" fill="#fff" opacity="{r.uniform(.25,.8):.2f}"/>' for _ in range(w*h//k))
def svg(name, w, h, title, desc, body, defs='', css='', k=9000):
    open(f'{name}.svg', 'w', encoding='utf-8').write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>
<style>text{{font-family:{MONO};fill:#e6edf3;font-size:14px}}.k{{font-size:13px;font-weight:700;letter-spacing:2.5px;fill:{GOLD}}}.n{{font-family:{SANS};font-weight:700}}.p{{font-family:{SANS};font-size:16px;fill:#d5dbe6}}.d{{fill:#9aa7bd;font-size:13px}}.tw{{animation:tw 3s ease-in-out infinite alternate}}@keyframes tw{{from{{opacity:.6}}to{{opacity:1}}}}{css}@media (prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#080b20"/><stop offset="1" stop-color="#04050d"/></linearGradient>{defs}</defs>
<rect width="{w}" height="{h}" rx="12" fill="url(#bg)"/>{stars(w,h,name,k)}
{body}
</svg>
''')


# --- scene: one planet per ring, asteroids on the last ring, one shared period, so nothing meets
W, H, CX, CY, PER = 900, 560, 450, 282, 84
RINGS = [(172+38*i, 116+16*i) for i in range(6)]
PHASE = [0, .5, .19, .69, .36]
RAD = [24, 24, 24, 21, 21]
BELT = [.86, .02, .6]  # phases of the named asteroids
css = ''.join(f'@keyframes x{i}{{from{{transform:translateX(-{rx}px)}}to{{transform:translateX({rx}px)}}}}@keyframes y{i}{{from{{transform:translateY(-{ry}px)}}to{{transform:translateY({ry}px)}}}}' for i, (rx, ry) in enumerate(RINGS))
css += f'.o{{animation-duration:{PER/2}s;animation-timing-function:cubic-bezier(.3642,0,.6358,1);animation-iteration-count:infinite;animation-direction:alternate}}.m{{animation:m 9s linear infinite}}@keyframes m{{to{{transform:rotate(360deg)}}}}.lb{{font-size:13.5px;text-anchor:middle;paint-order:stroke;stroke:#04050d;stroke-width:4px}}'
defs = '<radialGradient id="halo"><stop offset=".3" stop-color="#ffc94d" stop-opacity=".6"/><stop offset="1" stop-color="#ffb020" stop-opacity="0"/></radialGradient><clipPath id="face"><circle r="40"/></clipPath>'
defs += ''.join(grad(f'p{i}', p[6], p[7]) for i, p in enumerate(PLANETS))
b = '<text x="26" y="36" style="letter-spacing:1.8px">SOLAR SYSTEM · @' + LOGIN.upper() + '</text>'
asteroids = [r['name'] for r in public[:len(BELT)]]
b += f'<g transform="translate({CX} {CY})">' + ''.join(f'<ellipse rx="{rx}" ry="{ry}" fill="none" stroke="#8fa0c4" stroke-opacity=".3" stroke-dasharray="2 5"/>' for rx, ry in RINGS[:5])
b += f'<circle class="tw" r="104" fill="url(#halo)"/><image href="{AV}" x="-40" y="-40" width="80" height="80" clip-path="url(#face)"/><circle r="40" fill="none" stroke="{GOLD}" stroke-width="3.5"/>'
def orbit(ring, ph, body): return f'<g class="o" style="animation-name:x{ring};animation-delay:-{ph*PER:.2f}s"><g class="o" style="animation-name:y{ring};animation-delay:-{(ph+.75)%1*PER:.2f}s">{body}</g></g>'
if asteroids:
    rnd, (rx, ry) = random.Random(7), RINGS[5]
    for q in (2*math.pi*j/150 for j in range(150)):
        k = 1 + rnd.uniform(-.022, .022)
        b += f'<circle cx="{rx*k*math.cos(q):.0f}" cy="{ry*k*math.sin(q):.0f}" r="{rnd.choice([.8, 1.1, 1.6])}" fill="#a3a8b8" opacity="{rnd.uniform(.35, .8):.2f}"/>'
for i, p in enumerate(PLANETS):
    r, langs = RAD[i], p[3]
    moons = ''.join(f'<circle cx="{(r+9)*math.cos(q):.1f}" cy="{(r+9)*math.sin(q):.1f}" r="4.2" fill="{LIGHT[l]}" stroke="#04050d"/>' for l, q in ((l, 2*math.pi*j/len(langs)) for j, l in enumerate(langs)))
    b += orbit(i, PHASE[i], f'<g class="m" style="animation-duration:{10+i*2}s">{moons}</g><circle r="{r}" fill="url(#p{i})"/><g transform="scale({r/17:.2f})">{GLYPH[p[5]]}</g><text class="lb" y="{r+26}">{p[8]}</text>')
for ph, n in zip(BELT, asteroids): b += orbit(5, ph, f'{ROCK}<text class="lb" y="22" style="font-size:12.5px">{escape(clip(n, 21))}</text>')
b += f'</g><text class="d" x="26" y="{H-16}">moons:</text>'
x = 84
for n, _, c1, *_ in MOONS:
    b += f'<circle cx="{x}" cy="{H-20}" r="4.5" fill="{c1}"/><text class="d" x="{x+9}" y="{H-16}">{n}</text>'; x += len(n)*7.9+27
b += f'<text class="d" x="{W-26}" y="{H-16}" text-anchor="end">planets = projects{" · asteroids = public repos" * bool(asteroids)}</text>'
svg('solar-system', W, H, f'Solar system of {NAME}', NAME + ' is the sun. Planets are projects and their moons are the languages used: ' + '; '.join(f'{p[8]} ({", ".join(p[3])})' for p in PLANETS) + '.' + (' Asteroids are public repositories: ' + ', '.join(asteroids) + '.' if asteroids else ''), b, defs, css, 5200)

# --- the sun
b = f'<text class="k" x="36" y="46">THE SUN</text><text class="n" x="36" y="92" style="font-size:32px">{NAME}</text>'
b += ''.join(f'<text class="p" x="36" y="{126+i*24}" style="font-size:17px">{l}</text>' for i, l in enumerate(BIO))
b += f'<text class="d" x="36" y="208">{escape(" · ".join(filter(None, [user["location"], (user["company"] or "").lstrip("@"), ROLE, CERT])))}</text><path d="M36 232H864" stroke="#8fa0c4" stroke-opacity=".22"/>'
st = [(f'{(today-STARTED).days//365}+', 'years on data connectivity'), (PLATFORMS, 'data platforms'), (CONNECTORS, 'connectors built'), (MERGED_PRS, 'merged pull requests')]
for x, (n, l) in zip((36, 290, 480, 670), st): b += f'<text class="n" x="{x}" y="274" style="font-size:28px">{n}</text><text class="d" x="{x}" y="297">{l}</text>'
b += f'<g transform="translate(786 116)"><circle class="tw" r="92" fill="url(#halo)"/><image href="{AV}" x="-62" y="-62" width="124" height="124" clip-path="url(#f2)"/><circle r="62" fill="none" stroke="{GOLD}" stroke-width="4"/></g>'
svg('about', 900, 322, f'The sun: {NAME}', ' '.join(BIO) + ' ' + ', '.join(f'{n} {l}' for n, l in st) + '.', b, '<radialGradient id="halo"><stop offset=".5" stop-color="#ffc94d" stop-opacity=".5"/><stop offset="1" stop-color="#ffb020" stop-opacity="0"/></radialGradient><clipPath id="f2"><circle r="62"/></clipPath>')

# --- planets (projects) and asteroids (public repositories)
A = f'{S} opacity=".95"'
art = {
 'model': f'<g {A}><rect x="14" y="16" width="26" height="38" rx="4"/><path d="M20 26H34M20 34H34M20 42H28M48 35H64M58 29L64 35L58 41M76 54V38M86 54V26M96 54V16"/></g>',
 'lock': f'<g {A}><rect x="40" y="32" width="30" height="24" rx="4"/><path d="M46 32V24A9 9 0 0 1 64 24V32M55 41V47M12 44H30M80 44H98"/></g>',
 'hub': f'<g {A}><circle cx="55" cy="35" r="8"/>' + ''.join(f'<path d="M{55+8*math.cos(q):.0f} {35+8*math.sin(q):.0f}L{55+30*math.cos(q):.0f} {35+22*math.sin(q):.0f}"/><circle cx="{55+34*math.cos(q):.0f}" cy="{35+25*math.sin(q):.0f}" r="3.5"/>' for q in (2*math.pi*j/7-1.57 for j in range(7))) + '</g>',
 'tunnel': f'<g {A}><rect x="10" y="24" width="18" height="22" rx="3"/><rect x="82" y="24" width="18" height="22" rx="3"/><path d="M28 28H82M28 42H82" stroke-dasharray="4 5"/><path d="M42 35H68M62 30L68 35L62 40"/></g>',
 'api': f'<g {A}><path d="M34 18L16 35L34 52M76 18L94 35L76 52M62 14L48 56"/></g>',
 'repo': f'<g {A}><circle cx="40" cy="18" r="6"/><circle cx="40" cy="52" r="6"/><circle cx="72" cy="26" r="6"/><path d="M40 24V46M72 32C72 42 52 38 43 46"/></g>'}
ROCK_COLORS = [('#fde68a', '#b45309'), ('#7dd3fc', '#0369a1'), ('#c4b5fd', '#6d28d9')]
cards = [('planet-'+p[0], *p[1:8]) for p in PLANETS]
for i, r in enumerate(repos[:3]):  # newest pushes; more would bury the project cards
    text = textwrap.wrap(r['description'] or 'Public repository on GitHub.', 31, max_lines=3, placeholder='…')
    cards.append((f"repo-{r['name']}", clip(r['name'], 22), text, [clip(r['language'] or 'Code', 16)], 'open →', 'repo', *ROCK_COLORS[i]))
for i, (f, t, d, langs, when, a_, c1, c2) in enumerate(cards):
    rock = i >= len(PLANETS)
    b = f'<text class="k" x="26" y="38">{f"ASTEROID {i-len(PLANETS)+1:02}" if rock else f"PLANET {i+1:02}"}</text><text class="n" x="26" y="72" style="font-size:21px">{escape(t)}</text>'
    b += ''.join(f'<text class="p" x="26" y="{102+j*22}">{escape(l)}</text>' for j, l in enumerate(d))
    b += f'<rect x="314" y="58" width="110" height="70" rx="8" fill="{c2}" fill-opacity=".38" stroke="{c1}" stroke-opacity=".45"/><g transform="translate(314 58)">{art[a_]}</g>'
    b += f'<g transform="translate(400 32) scale(1.4)">{ROCK}</g>' if rock else '<circle cx="400" cy="32" r="12" fill="url(#g)"/><ellipse cx="400" cy="32" rx="20" ry="5" fill="none" stroke="#dbe4f5" stroke-opacity=".7" stroke-width="1.4" transform="rotate(-16 400 32)" stroke-dasharray="33 18 100"/>'
    x = 31
    for l in langs: b += f'<circle cx="{x}" cy="178" r="5" fill="{LIGHT.get(l, '#c9cede')}"/><text class="d" x="{x+10}" y="182">{escape(l)}</text>'; x += len(l)*7.9+27
    b += f'<text class="d" x="424" y="182" text-anchor="end">{when}</text>'
    svg(f, 450, 204, t, ' '.join(d) + f' {", ".join(langs)}. ' + ('Public repository.' if rock else when), b, grad('g', c1, c2))

# --- moons (languages)
b = '<text class="k" x="36" y="46">MOONS</text><text class="d" x="864" y="46" text-anchor="end">languages · share of my work commits that touch each, 2022–2026</text>'
for i, (n, pc, c1, c2, uses) in enumerate(MOONS):
    y = 84 + i*48
    b += f'<circle cx="52" cy="{y+4}" r="17" fill="url(#q{i})"/><g transform="translate(52 {y+4})">{GLYPH[n]}</g><text x="84" y="{y+10}" class="n" style="font-size:17px">{n}</text>'
    b += f'<rect x="196" y="{y-6}" width="594" height="10" rx="5" fill="#fff" fill-opacity=".1"/><rect x="196" y="{y-6}" width="{594*pc/100:.0f}" height="10" rx="5" fill="{c1}"/><text x="864" y="{y+4}" text-anchor="end">{pc}%</text><text class="d" x="196" y="{y+22}">{' · '.join(uses)}</text>'
svg('moons', 900, 368, 'Moons', 'Share of work commits that touch each language: ' + '. '.join(f'{p[0]} {p[1]}%, for {", ".join(p[4])}' for p in MOONS) + '.', b, ''.join(grad(f'q{i}', p[2], p[3]) for i, p in enumerate(MOONS)))

# --- elements (stack)
COL = ['#fdba74', '#93c5fd', '#6ee7b7', '#c4b5fd', '#fde68a', '#fda4af']
b = '<text class="k" x="36" y="46">ELEMENTS</text><text class="d" x="864" y="46" text-anchor="end">what I build with</text>'
for i, (k, v) in enumerate(EL):
    x0, y = (36, 88) if i % 2 == 0 else (466, 88); y += i//2*66
    b += f'<text class="d" x="{x0}" y="{y}">{k}</text>'; x = x0
    for t in v:
        w = len(t)*8.1+20; b += f'<rect x="{x:.0f}" y="{y+10}" width="{w:.0f}" height="26" rx="13" fill="{COL[i]}" fill-opacity=".14" stroke="{COL[i]}" stroke-opacity=".55"/><text x="{x+w/2:.0f}" y="{y+28}" text-anchor="middle" style="font-size:13.5px">{t}</text>'; x += w+8
    assert x < (456 if i % 2 == 0 else 880), (k, x)
svg('elements', 900, 290, 'Elements: tech stack', '. '.join(f'{k}: {", ".join(v)}' for k, v in EL), b)

# --- orbit log
COLORS = {'NONE': '#1b2140', 'FIRST_QUARTILE': '#3b46a0', 'SECOND_QUARTILE': '#5b6be0', 'THIRD_QUARTILE': '#9aa6ff', 'FOURTH_QUARTILE': '#ffd27a'}
weeks = [w['contributionDays'] for w in calendar['weeks']]
days = [d for w in weeks for d in w]
assert len(weeks) >= 26 and all(d['contributionLevel'] in COLORS for d in days), 'unexpected calendar data'

total, active = calendar['totalContributions'], sum(d['contributionCount'] > 0 for d in days)
streak = run = 0
for d in days:
    run = run + 1 if d['contributionCount'] else 0
    streak = max(streak, run)
plural = lambda n, word: f'{n} {word}' + ('' if n == 1 else 's')
b = '<text class="k" x="36" y="46">ORBIT LOG · 26 WEEKS</text>'
for col, week in enumerate(weeks[-26:]):
    for d in week:
        row = dt.date.fromisoformat(d['date']).isoweekday() % 7
        b += f'<rect x="{36+col*21}" y="{74+row*21}" width="17" height="17" rx="3" fill="{COLORS[d["contributionLevel"]]}"/>'
stats = ('ACTIVE DAYS', plural(active, 'day')), ('LONGEST ORBIT', plural(streak, 'day')), ('REVOLUTIONS THIS YEAR', plural(total, 'contribution'))
for i, (label, value) in enumerate(stats):
    b += f'<text class="d" x="622" y="{84+i*54}" style="letter-spacing:1.5px">{label}</text><text class="n" x="622" y="{108+i*54}" style="font-size:21px">{value}</text>'
b += f'<text class="d" x="36" y="246">public GitHub activity as of {today.day} {today:%b %Y}</text>'

svg('contributions', 900, 268, 'Orbit log', f"{plural(total, 'contribution')} in the last year, {plural(active, 'active day')}, longest streak {plural(streak, 'day')}, as of {today}.", b)

# --- README: refresh alt texts and the cards between the cards markers
alt = lambda f: re.search(r'<desc id="d">(.*?)</desc>', open(f'{f}.svg', encoding='utf-8').read())[1].replace('"', '&quot;')
imgs = []
for f, *_ in cards:
    img = f'<img src="./{f}.svg" width="49%" alt="">'
    imgs.append(f'<a href="https://github.com/{LOGIN}/{f[5:]}">{img}</a>' if f.startswith('repo-') else img)
text = open('README.md', encoding='utf-8').read()
text, n = re.subn(r'(<!-- cards -->\n).*?(<!-- /cards -->)', lambda m: m[1] + '\n'.join(imgs) + '\n' + m[2], text, flags=re.S)
assert n == 1, 'README.md needs one <!-- cards --> ... <!-- /cards --> block'
text = re.sub(r'(<img src="\./([\w.-]+)\.svg"[^>]*alt=")[^"]*', lambda m: m[1] + alt(m[2]), text)
open('README.md', 'w', encoding='utf-8').write(text)
for old in {f for g in ('repo-*', 'planet*', 'moon*') for f in glob.glob(g + '.svg')} - {'moons.svg'} - {f'{c[0]}.svg' for c in cards}: os.remove(old)
print('repos', [r['name'] for r in repos], '| contributions', total, '|', today)
