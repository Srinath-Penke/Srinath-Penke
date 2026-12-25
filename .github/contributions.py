"""Redraws contributions.svg from the public GitHub contribution calendar."""
import datetime as dt, json, random, subprocess

LOGIN = 'Srinath-Penke'
QUERY = '''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'''
COLORS = {'NONE': '#1b2140', 'FIRST_QUARTILE': '#3b46a0', 'SECOND_QUARTILE': '#5b6be0', 'THIRD_QUARTILE': '#9aa6ff', 'FOURTH_QUARTILE': '#ffd27a'}
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
W, H = 900, 268

out = subprocess.run(['gh', 'api', 'graphql', '-f', f'query={QUERY}', '-f', f'login={LOGIN}'], check=True, capture_output=True, text=True).stdout
calendar = json.loads(out)['data']['user']['contributionsCollection']['contributionCalendar']
weeks = [w['contributionDays'] for w in calendar['weeks']]
days = [d for w in weeks for d in w]
assert len(weeks) >= 26 and all(d['contributionLevel'] in COLORS for d in days), 'unexpected calendar data'

total, active = calendar['totalContributions'], sum(d['contributionCount'] > 0 for d in days)
streak = run = 0
for d in days:
    run = run + 1 if d['contributionCount'] else 0
    streak = max(streak, run)
last = dt.date.fromisoformat(days[-1]['date'])
plural = lambda n, word: f'{n} {word}' + ('' if n == 1 else 's')

rnd = random.Random('contributions')
body = ''.join(f'<circle cx="{rnd.uniform(6,W-6):.0f}" cy="{rnd.uniform(6,H-6):.0f}" r="{rnd.choice([.7,.9,1.2])}" fill="#fff" opacity="{rnd.uniform(.25,.8):.2f}"/>' for _ in range(W*H//9000))
body += '\n<text class="k" x="36" y="46">ORBIT LOG · 26 WEEKS</text>'
for col, week in enumerate(weeks[-26:]):
    for d in week:
        row = dt.date.fromisoformat(d['date']).isoweekday() % 7
        body += f'<rect x="{36+col*21}" y="{74+row*21}" width="17" height="17" rx="3" fill="{COLORS[d["contributionLevel"]]}"/>'
stats = ('ACTIVE DAYS', plural(active, 'day')), ('LONGEST ORBIT', plural(streak, 'day')), ('REVOLUTIONS THIS YEAR', plural(total, 'contribution'))
for i, (label, value) in enumerate(stats):
    body += f'<text class="d" x="622" y="{84+i*54}" style="letter-spacing:1.5px">{label}</text><text class="n" x="622" y="{108+i*54}" style="font-size:21px">{value}</text>'
body += f'<text class="d" x="36" y="246">public GitHub activity as of {last.day} {last:%b %Y}</text>'

with open('contributions.svg', 'w', encoding='utf-8') as f:
    f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Orbit log</title><desc id="d">{plural(total, 'contribution')} in the last year, {plural(active, 'active day')}, longest streak {plural(streak, 'day')}, as of {last}.</desc>
<style>text{{font-family:{MONO};fill:#e6edf3;font-size:14px}}.k{{font-size:13px;font-weight:700;letter-spacing:2.5px;fill:#ffd27a}}.n{{font-family:{SANS};font-weight:700}}.d{{fill:#9aa7bd;font-size:13px}}</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#080b20"/><stop offset="1" stop-color="#04050d"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>{body}
</svg>
''')
print(total, active, streak, last)
