"""Generate an original SVG map of the user's public, non-fork repositories."""
import argparse
import json
import math
import os
import random
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

def fetch_repos(login):
    result = []
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-galaxy", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for page in range(1, 1001):
        url = f"https://api.github.com/users/{quote(login, safe='')}/repos?type=owner&per_page=100&page={page}&sort=full_name"
        with urlopen(Request(url, headers=headers), timeout=40) as response:
            data = json.load(response)
        if not isinstance(data, list):
            raise RuntimeError("GitHub did not return a repository list")
        result.extend(r for r in data if not r.get("private", True) and not r.get("fork", False))
        if len(data) < 100:
            return result
    raise RuntimeError("Pagination limit exceeded")

def draw(login, repos=None, demo=False):
    # Only repository nodes are data; small background stars are decorative.
    ranked = sorted(repos or [], key=lambda r: (int(r.get("stargazers_count", 0)), r.get("pushed_at") or "", r.get("name") or ""), reverse=True)
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in ranked)
    shown = ranked[:24]
    palette = ["#A5B4FC", "#BF5AF2", "#649FFF", "#B4A2FF", "#7F82EE", "#8CD6FA"]
    rng = random.Random(2026)
    pieces = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="444" viewBox="0 0 1000 444" role="img" aria-labelledby="title desc">
<title id="title">Repository Galaxy</title><desc id="desc">Public non-fork repositories visualized as glowing nodes; node size and brightness represent GitHub stars.</desc>
<defs>
 <radialGradient id="bg" cx="37%" cy="53%" r="81%"><stop stop-color="#202751"/><stop offset="0.55" stop-color="#121A34"/><stop offset="1" stop-color="#0D1117"/></radialGradient>
 <radialGradient id="core"><stop stop-color="#D8D5FF" stop-opacity=".58"/><stop offset=".3" stop-color="#9277EB" stop-opacity=".23"/><stop offset="1" stop-color="#5E5CE6" stop-opacity="0"/></radialGradient>
 <clipPath id="clip"><rect x="2" y="2" width="996" height="440" rx="18"/></clipPath>
</defs>
<rect x="1" y="1" width="998" height="442" rx="19" fill="url(#bg)" stroke="#414D88" stroke-width="2"/>
<g clip-path="url(#clip)">
''']
    def add(s): pieces.append(s)
    def label(x, y, value, size=13, color="#A8B3CB", weight="normal", anchor="start"):
        add(f'<text x="{x}" y="{y}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')
    for i in range(180):
        x, y = rng.uniform(16, 605), rng.uniform(70, 425)
        r = rng.choice([.6, .8, 1.1])
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#A3B2F5" opacity="{rng.uniform(.1,.42):.2f}"/>')
    # Flattened orbital rings, rotated to suggest a spiral galaxy.
    add('<g transform="rotate(-14 305 233)" fill="none" stroke="#8790E3" stroke-opacity=".22">')
    for rx, ry in [(92,42),(150,71),(211,100),(267,132)]:
        add(f'<ellipse cx="305" cy="233" rx="{rx}" ry="{ry}" stroke-dasharray="2 4"/>')
    add('</g><ellipse cx="305" cy="233" rx="144" ry="88" fill="url(#core)"/>')
    add('<circle cx="305" cy="233" r="7" fill="#F0E7FF"/><circle cx="305" cy="233" r="17" fill="none" stroke="#BF5AF2" stroke-opacity=".6"><animate attributeName="r" values="14;22;14" dur="4s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values=".6;.15;.6" dur="4s" repeatCount="indefinite"/></circle>')
    label(34,40,"REPOSITORY GALAXY",15,"#A5B4FC","bold")
    label(34,61,"@"+login,12)
    label(305,258,login,12,"#E3DFFF","bold","middle")
    add('<rect x="638" y="22" width="340" height="400" rx="14" fill="#0E1528" fill-opacity=".9" stroke="#2F3D68"/>')
    label(658,49,"PUBLIC REPOSITORIES",12,"#A5B4FC","bold")
    label(658,84,"—" if repos is None else len(ranked),30,"#F4F5FF","bold")
    label(833,49,"TOTAL STARS",12,"#A5B4FC","bold")
    label(833,84,"—" if repos is None else total_stars,30,"#F4F5FF","bold")
    add('<path d="M658 101H957" stroke="#2C3858"/>')
    if repos is None:
        label(658,137,"Waiting for first workflow run",12,"#C4B5FD")
        label(658,161,"Run Update profile widgets",12)
        label(658,181,"to load real repository data.",11)
    elif not ranked:
        label(658,137,"No public, non-fork repos found.",11)
    else:
        label(658,124,"TOP REPOSITORIES",11,"#8FA8FF","bold")
        for n, repo in enumerate(shown[:7]):
            color=palette[n%len(palette)]
            y=151+n*34
            raw=str(repo.get("name","Repository"))
            name=raw if len(raw)<=29 else raw[:26]+"..."
            add(f'<circle cx="664" cy="{y-4}" r="4" fill="{color}"/>')
            label(675,y,name,12,"#E6EBFF")
            label(955,y,str(repo.get("stargazers_count",0))+" ★",12,"#A5B4FC",anchor="end")
            if n<6:
                add(f'<path d="M658 {y+13}H957" stroke="#1F2C49"/>')
        label(658,405,f"{len(shown)} of {len(ranked)} repositories mapped",11)
    for i, repo in enumerate(shown):
        ring=i%4
        slot=i//4
        theta=math.radians(32+ring*33+slot*60)
        rx,ry=[(91,42),(150,71),(211,100),(266,132)][ring]
        xx=rx*math.cos(theta); yy=ry*math.sin(theta)
        ang=math.radians(-14)
        x=305+xx*math.cos(ang)-yy*math.sin(ang)
        y=233+xx*math.sin(ang)+yy*math.cos(ang)
        n=max(0,int(repo.get("stargazers_count",0)))
        radius=min(10,3.7+math.sqrt(n)*1.7)
        color=palette[i%len(palette)]
        alpha=min(1,.62+.12*math.log1p(n))
        add(f'<g><title>{escape(str(repo.get("name","Repository")))}: {n} stars</title>')
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius+4:.2f}" fill="{color}" opacity=".13"/>')
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" opacity="{alpha:.2f}" stroke="#E0DFFF" stroke-width=".5"/><circle cx="{x-.8:.2f}" cy="{y-.8:.2f}" r="1" fill="#F6F0FF"/></g>')
    label(34,415,"DEMO DATA / NOT ACCOUNT STATISTICS" if demo else "Nodes = repositories · Size / brightness = GitHub stars",11,"#8FA8FF")
    add('</g></svg>')
    return "\n".join(pieces)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--login",required=True); p.add_argument("--output",default="assets/repository-galaxy.svg")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--placeholder",action="store_true"); mode.add_argument("--demo",action="store_true")
    args=p.parse_args()
    if args.placeholder: repos=None
    elif args.demo:
        repos=[{"name":f"Demo project {i+1:02}", "stargazers_count":(i*7)%19,"pushed_at":"2026-12-01"} for i in range(18)]
    else: repos=fetch_repos(args.login)
    target=Path(args.output); target.parent.mkdir(parents=True,exist_ok=True)
    # Atomically replace the old image only after a successful API fetch and render.
    tmp=target.with_name(target.name+".tmp"); tmp.write_text(draw(args.login,repos,args.demo),encoding="utf-8"); tmp.replace(target)
if __name__=="__main__": main()
