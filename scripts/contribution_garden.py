"""Render a pixel-art greenhouse from Contribution City's real daily counts."""
import argparse
from datetime import date, timedelta
from pathlib import Path
import math
import random
import re
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

PATTERN=re.compile(r"(\d{4}-\d{2}-\d{2}):\s+(\d+) contributions?")
def read_weeks(source):
    days={}
    for el in ET.parse(source).getroot().iter():
        if el.tag.rsplit("}",1)[-1]=="title":
            m=PATTERN.fullmatch((el.text or "").strip())
            if m:
                d=date.fromisoformat(m[1])
                if d in days: raise ValueError("Duplicate date in city calendar")
                days[d]=int(m[2])
    if not days: raise ValueError("Contribution City has no daily data")
    end=max(days); start=end-timedelta(days=83)
    dates=[start+timedelta(days=i) for i in range(84)]
    if any(d not in days for d in dates): raise ValueError("Need 84 consecutive calendar days")
    return [(dates[i],dates[i+6],sum(days[d] for d in dates[i:i+7])) for i in range(0,84,7)]

def render(periods):
    if len(periods)!=12: raise ValueError("Garden requires 12 complete periods")
    counts=[r[2] for r in periods]; total=sum(counts); peak=max(counts); active=sum(n>0 for n in counts)
    begin,end=periods[0][0],periods[-1][1]
    parts=['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="400" viewBox="0 0 250 100" role="img" aria-labelledby="title desc">
<title id="title">Contribution Garden</title><desc id="desc">Twelve planters represent the most recent 84 days of GitHub activity. Each is one consecutive seven-day period. Plant height scales with contribution count; an empty planter represents zero contributions.</desc>
<defs><clipPath id="frame"><rect x=".4" y=".4" width="249.2" height="99.2" rx="4"/></clipPath>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#141b3b"/><stop offset=".7" stop-color="#33345d"/><stop offset="1" stop-color="#4b3d65"/></linearGradient>
<linearGradient id="floor" x2="0" y2="1"><stop stop-color="#242a48"/><stop offset="1" stop-color="#101735"/></linearGradient>
<radialGradient id="moonlight"><stop stop-color="#b5b8ff" stop-opacity=".17"/><stop offset="1" stop-color="#b5b8ff" stop-opacity="0"/></radialGradient></defs>
<g clip-path="url(#frame)"><rect width="250" height="100" fill="url(#sky)"/><ellipse cx="193" cy="29" rx="49" ry="30" fill="url(#moonlight)"/><g shape-rendering="crispEdges">''']
    def add(s):parts.append(s)
    def rect(x,y,w,h,fill,opacity=None):
        a='' if opacity is None else f' opacity="{opacity}"'
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{a}/>')
    def text(x,y,s,size=3.2,fill="#c7cdef",weight="normal",anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{fill}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    rng=random.Random(56)
    for _ in range(64):
        x=rng.randrange(8,243);y=rng.randrange(20,53)
        rect(x,y,rng.choice([.6,.8,1]),.8,rng.choice(["#c4b5fd","#b1c7ff","#eddcff"]),rng.choice([.25,.45,.7]))
    add('<path d="M187 23h6v2h3v3h2v6h-2v3h-3v2h-6v-2h-3v-3h-2v-6h2v-3h3z" fill="#d1c7f5"/>')
    add('<path d="M0 52h12v-5h12v-4h13v5h14v6h15v-8h14v-5h13v6h16v-3h15v7h15v-4h17v-5h13v3h13v7h15v-5h20v4h21v-3h11v14H0z" fill="#2b3458"/>')
    for x,h in [(7,15),(16,10),(30,12),(42,18),(56,10),(70,14),(85,11),(96,16),(112,10),(126,15),(141,12),(156,17),(172,12),(185,9),(201,17),(214,11),(231,14),(246,15)]:
        y=64-h
        add(f'<path d="M{x} {y}h2v3h2v3h2v4h3v3h-5v4h-3v-4h-5v-3h3v-4h2v-3h1z" fill="#182744" opacity=".9"/>')
    rect(0,18,250,2,"#131b34");rect(0,62,250,2,"#586081")
    for x in (8,62,125,188,240):rect(x,20,1.4,42,"#62749e",.35)
    add('<path d="M8 19 42 3M62 19 91 3M188 19 159 3M240 19 208 3" stroke="#7581ae" stroke-opacity=".18" stroke-width="1"/>')
    rect(0,64,250,36,"url(#floor)")
    for y in (70,83,94):rect(0,y,250,.45,"#5a6185",.45)
    add('<path d="M14 64 0 92M57 64 39 100M102 64 93 100M146 64 156 100M193 64 213 100M236 64 250 92" stroke="#41496c" stroke-width=".5"/>')
    rect(5,80,240,2,"#665a83");rect(5,82,240,2,"#1a1d39");rect(9,83,2,9,"#353952");rect(239,83,2,9,"#353952")
    leaves=["#5e90ae","#76a3b7","#8ba9d2","#8b95d9"];blossoms=["#a5b4fc","#c4b5fd","#b69be4","#9badf8"]
    for i,(first,last,n) in enumerate(periods):
        x=15+20*i
        add(f'<g><title>{first.isoformat()} to {last.isoformat()}: {n} contributions</title>')
        rect(x-6,73,12,2,"#8a79a8")
        add(f'<path d="M{x-5} 75h10l-1.5 5h-7z" fill="#625478"/>')
        rect(x-4,75,8,1,"#9c84b5");rect(x-3,72,6,1,"#3d344e")
        if n>0:
            height=11+int(24*math.log1p(n)/math.log1p(peak));top=72-height;stem=leaves[i%len(leaves)]
            rect(x-1,top+2,2,height-2,stem)
            for j in range(1,max(2,(height-3)//7)):
                yy=71-j*7
                if yy<=top+3:break
                if (i+j)%2:rect(x-4,yy,4,2,stem);rect(x-6,yy-2,3,2,leaves[(i+1)%len(leaves)])
                else:rect(x+1,yy,4,2,stem);rect(x+4,yy-2,3,2,leaves[(i+1)%len(leaves)])
            flower=blossoms[i%len(blossoms)]
            add(f'<g><rect x="{x-5}" y="{top-5}" width="10" height="10" rx="2" fill="{flower}" opacity=".10"><animate attributeName="opacity" values=".07;.2;.07" dur="{3+i%4}s" repeatCount="indefinite"/></rect>')
            rect(x-2,top-4,4,8,flower);rect(x-4,top-2,8,4,flower);rect(x-1,top-1,2,2,"#f2dbff");add('</g>')
        add('</g>')
    add('</g><rect x="0" y="0" width="250" height="20" fill="#11172b" opacity=".92"/>')
    text(8,8,"CONTRIBUTION GARDEN",4,"#c4b5fd","bold");text(8,14,f"{begin.strftime('%d %b')} — {end.strftime('%d %b %Y')}",3.1,"#a6b2d1")
    text(242,8,f"{total} contributions",4,"#ede9ff","bold","end");text(242,14,f"{active}/12 active weeks",3.1,"#a6b2d1",anchor="end")
    for i,(first,last,n) in enumerate(periods):text(15+20*i,88,n,3.2,"#d6cff8" if n else "#8590ac","bold" if n else "normal","middle")
    text(8,96,"Each planter = 7 days  ·  Height reflects contributions",2.8,"#a6b2d1");text(242,96,"84-DAY VIEW",2.8,"#a6b2d1",anchor="end")
    add('</g><rect x=".4" y=".4" width="249.2" height="99.2" rx="4" fill="none" stroke="#58628e" stroke-width=".4"/></svg>')
    return "\n".join(parts)
def main():
    p=argparse.ArgumentParser();p.add_argument("--city",default="assets/contribution-city.svg");p.add_argument("--output",default="assets/contribution-garden.svg");args=p.parse_args()
    svg=render(read_weeks(args.city));dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name(dest.name+".tmp");tmp.write_text(svg,encoding="utf-8");tmp.replace(dest)
if __name__=="__main__":main()
