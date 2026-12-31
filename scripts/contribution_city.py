"""Build a GitHub contribution skyline, using only Python's standard library."""
import argparse
import json
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

QUERY = '''query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount } } } } } }'''

def fetch(login):
    token = os.environ['GITHUB_TOKEN']
    req = Request('https://api.github.com/graphql', data=json.dumps({'query': QUERY, 'variables': {'login': login}}).encode(), headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'contribution-city'})
    with urlopen(req, timeout=45) as response:
        result = json.load(response)
    if result.get('errors') or not result.get('data', {}).get('user'):
        raise RuntimeError('GitHub API returned an error: ' + str(result.get('errors', 'user not found')))
    return result['data']['user']['contributionsCollection']['contributionCalendar']

def render(login, calendar=None, demo=False):
    weeks = calendar['weeks'] if calendar else []
    tiles = [(i, d['weekday'], d['contributionCount'], d['date']) for i, week in enumerate(weeks) for d in week['contributionDays']]
    peak = max((t[2] for t in tiles), default=0)
    active = sum(t[2] > 0 for t in tiles)
    total = calendar['totalContributions'] if calendar else None
    items = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 490" role="img" aria-labelledby="title desc">
<title id="title">Contribution City</title><desc id="desc">Isometric visualization of GitHub activity over the past year.</desc>
<defs><radialGradient id="bg" cx="70%" cy="42%" r="85%"><stop stop-color="#17265C"/><stop offset="1" stop-color="#0D1117"/></radialGradient><linearGradient id="light" x2="0" y2="1"><stop stop-color="#C4B5FD"/><stop offset="1" stop-color="#5E5CE6"/></linearGradient></defs>
<rect x="1" y="1" width="998" height="488" rx="24" fill="url(#bg)" stroke="#414D88" stroke-opacity=".65" stroke-width="2"/>
<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace"><text x="38" y="55" font-size="13" letter-spacing="3" font-weight="bold" fill="#A5B4FC">CONTRIBUTION CITY</text>''']
    def label(x,y,value,size=14,color='#A8B3D2',weight='normal'):
        items.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')
    label(38,105,f'{total:,}' if total is not None else '—',43,'#FFFFFF','bold')
    label(38,131,'contributions in the last year',12)
    label(38,168,f'{active} active days' if calendar else 'Awaiting first workflow run')
    label(38,191,f'Busiest day: {peak}' if calendar else 'No activity data loaded')
    label(38,443,'@'+login,13,'#8FA8FF','bold')
    label(38,465,'DEMO DATA / NOT ACCOUNT STATISTICS' if demo else 'Each building is one day.',11,'#8B95A7')
    items.append('</g>')
    if not calendar:
        items.append('<text x="650" y="245" text-anchor="middle" fill="#A5B4FC" font-family="monospace" font-size="15">Run Update profile widgets in Actions</text>')
    for c,r,n,date in sorted(tiles,key=lambda t:t[0]*4+t[1]*5):
        x=390+c*10.0-r*8.0; y=150+c*4.1+r*5.3
        h=2 if n==0 else 8+108*math.log1p(n)/math.log1p(peak)
        a,b=9.1,3.7; dx,dy=7.2,4.8
        top=[(x,y-h),(x+a,y+b-h),(x+a-dx,y+b+dy-h),(x-dx,y+dy-h)]
        def poly(points,fill):
            pts=' '.join(f'{px:.1f},{py:.1f}' for px,py in points)
            return f'<polygon points="{pts}" fill="{fill}" stroke="#161D45" stroke-opacity=".42" stroke-width=".5"/>'
        p,q,s,t=top
        def down(p): return (p[0],p[1]+h)
        items.append(f'<g><title>{escape(date)}: {n} contributions</title>')
        items.append(poly([t,s,down(s),down(t)], '#3947A3' if n else '#1C2440'))
        items.append(poly([q,s,down(s),down(q)], '#6975EF' if n else '#242D4D'))
        items.append(poly(top, '#C4B5FD' if n else '#354063'))
        items.append('</g>')
    items.append('</svg>')
    return '\n'.join(items)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--login', required=True); p.add_argument('--output', default='assets/contribution-city.svg'); p.add_argument('--placeholder',action='store_true'); p.add_argument('--demo',action='store_true'); args=p.parse_args()
    if args.demo:
        from datetime import date,timedelta
        import random
        rng=random.Random(42); start=date(2025,12,14)
        weeks=[{'contributionDays':[{'date':str(start+timedelta(days=i*7+j)), 'weekday':j,'contributionCount':rng.choice([0,0,0,1,2,4,7,12,25])} for j in range(7)]} for i in range(52)]
        calendar={'weeks':weeks,'totalContributions':sum(d['contributionCount'] for w in weeks for d in w['contributionDays'])}
    else: calendar=None if args.placeholder else fetch(args.login)
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(render(args.login,calendar,args.demo),encoding='utf-8')
if __name__=='__main__': main()
