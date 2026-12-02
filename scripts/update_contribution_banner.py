"""Render a greeting over the actual public GitHub contribution calendar."""
import json
import math
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

FONT = json.loads("{\"H\":[\"1001\",\"1001\",\"1001\",\"1111\",\"1001\",\"1001\",\"1001\"],\"e\":[\"0000\",\"0000\",\"0110\",\"1001\",\"1111\",\"1000\",\"0111\"],\"l\":[\"1\",\"1\",\"1\",\"1\",\"1\",\"1\",\"1\"],\"o\":[\"0000\",\"0000\",\"0110\",\"1001\",\"1001\",\"1001\",\"0110\"],\",\":[\"0\",\"0\",\"0\",\"0\",\"0\",\"1\",\"1\"],\"T\":[\"11111\",\"00100\",\"00100\",\"00100\",\"00100\",\"00100\",\"00100\"],\"h\":[\"1000\",\"1000\",\"1010\",\"1101\",\"1001\",\"1001\",\"1001\"],\"r\":[\"000\",\"000\",\"101\",\"110\",\"100\",\"100\",\"100\"],\"!\":[\"1\",\"1\",\"1\",\"1\",\"1\",\"0\",\"1\"]}")
OUT = Path(__file__).resolve().parents[1] / "assets/profile/avish.svg"
COLORS = ["#161f1b", "#0e4429", "#006d32", "#26a641", "#39d353"]

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a and "data-level" in a:
            self.days.append({"date": a["data-date"], "level": int(a["data-level"])})

def render(days):
    days = sorted(days, key=lambda d: d["date"])
    if len(days) < 350 or len({d["date"] for d in days}) != len(days):
        raise ValueError("Incomplete contribution calendar")
    first = date.fromisoformat(days[0]["date"])
    start = first - timedelta(days=(first.weekday()+1)%7)
    cols = (date.fromisoformat(days[-1]["date"])-start).days//7+1
    phrase = "Hello, There!"
    length = sum(2 if c == " " else len(FONT[c][0])+1 for c in phrase)-1
    x0 = (cols-length)//2
    if x0 < 0:
        raise ValueError("Greeting does not fit calendar")
    letters = []
    for c in phrase:
        if c == " ":
            x0 += 2
            continue
        todo = [(x0+x,y) for y,row in enumerate(FONT[c]) for x,b in enumerate(row) if b=="1"]
        previous = todo[0]
        while todo:
            previous = min(todo, key=lambda p: math.dist(previous,p))
            todo.remove(previous)
            letters.append(previous)
        x0 += len(FONT[c][0])+1
    timing = {}
    points = []
    length = 0
    for cell in letters:
        point = (cell[0]*20+10,cell[1]*20+30)
        if points:
            length += math.dist(points[-1][0],point)
        points.append((point,length))
    timing = {cell:.8+4.2*d/length for cell,(_,d) in zip(letters,points)}
    cells = []
    for day in days:
        dt = date.fromisoformat(day["date"])
        x,y = (dt-start).days//7,(dt.weekday()+1)%7
        color = COLORS[day["level"]]
        animated = (x,y) in timing
        style = f' style="--base:{color};--delay:{timing[(x,y)]:.3f}s"' if animated else ""
        fill = "#57df83" if animated else color
        cells.append(f'<rect x="{x*20+2}" y="{y*20+22}" width="16" height="16" rx="3" fill="{fill}" class="{"letter" if animated else "day"}"{style}><title>{dt} · activity level {day["level"]}</title></rect>')
    motion = "M"+" L".join(f"{p[0]} {p[1]}" for p,_ in points)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{cols*20}" height="180" viewBox="0 0 {cols*20} 180" role="img" aria-labelledby="title desc">
<title id="title">Hello, There!</title><desc id="desc">Actual public contribution calendar for avish006, {days[0]["date"]} to {days[-1]["date"]}. The greeting is a decorative overlay on original activity cells.</desc>
<style>.day{{opacity:.55}}.pen{{display:none}}@media(prefers-reduced-motion:no-preference){{.letter{{animation:write .16s ease-out var(--delay) backwards}}.pen{{display:inline;animation:hide .2s 5s forwards}}@keyframes write{{from{{fill:var(--base)}}50%{{fill:#c0ffd0}}to{{fill:#57df83}}}}@keyframes hide{{to{{opacity:0}}}}}}</style>
<rect width="100%" height="100%" fill="#0d1511" rx="14"/>{"".join(cells)}
<g class="pen"><g opacity="0"><circle r="10" fill="#8affab" opacity=".18"/><circle r="6" fill="#b0ffc0"/><circle r="3" fill="#effff1"/><set attributeName="opacity" to="1" begin=".8s"/><animateMotion path="{motion}" begin=".8s" dur="4.2s" calcMode="paced" fill="freeze"/></g></g></svg>\n'''

def main():
    req = Request("https://github.com/users/avish006/contributions", headers={"User-Agent":"avish006-profile"})
    with urlopen(req, timeout=30) as response:
        parser = CalendarParser()
        parser.feed(response.read().decode("utf-8"))
    svg = render(parser.days)
    OUT.write_text(svg,encoding="utf-8")

if __name__ == "__main__":
    main()
