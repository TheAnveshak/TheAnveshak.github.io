import json, os, sys, random, urllib.request
from datetime import datetime, timedelta, timezone, date

LOGIN = os.environ.get("LOGIN", "TheAnveshak")
TOKEN = os.environ.get("GITHUB_TOKEN")
DAYS = int(os.environ.get("DAYS", "548"))
GROW = 25
HOLD = 32

CS, GAP, PAD, TOP = 11, 3, 10, 44
STEP = CS + GAP

PALETTES = {
    "": dict(empty="#ebedf0", levels=["#9be9a8", "#40c463", "#30a14e", "#216e39"], snake="#7b2cbf", text="#57606a"),
    "-dark": dict(empty="rgba(255,255,255,0.07)", levels=["#1f6f43", "#2ea043", "#3fb950", "#7ee787"], snake="#d2a8ff", text="#aab4be"),
}

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(a, b):
    iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN, "from": iso(a), "to": iso(b)}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def contributions():
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=DAYS)
    counts = {}
    if TOKEN:
        a = start
        while a < now:
            b = min(a + timedelta(days=364), now)
            counts.update(fetch(a, b))
            a = b
    else:
        random.seed(0)
        d = start.date()
        while d <= now.date():
            counts[d.isoformat()] = random.choice([0] * 7 + [1, 2, 3, 5, 9, 14])
            d += timedelta(1)
    first, last = start.date(), now.date()
    return {date.fromisoformat(k): v for k, v in counts.items() if first <= date.fromisoformat(k) <= last}, first


def grid(counts, first):
    origin = first - timedelta((first.weekday() + 1) % 7)
    cells = {}
    for d, v in counts.items():
        n = (d - origin).days
        cells[(n // 7, n % 7)] = v
    return cells, origin


def levels(cells):
    nz = sorted(v for v in cells.values() if v)
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)] if nz else [1, 1, 1]
    return {c: sum(v > t for t in q) for c, v in cells.items() if v}


def path(cells, ncols):
    food = {c for c, v in cells.items() if v}
    pos, steps, eaten = (-2, 0), [(-2, 0)], []

    def move(p):
        steps.append(p)
        if p in food:
            food.remove(p)
            eaten.append((len(steps) - 1, p))
        return p

    while food:
        tgt = min(food, key=lambda c: (c[0] // 3, abs(c[0] - pos[0]) + abs(c[1] - pos[1]), c[1]))
        while pos != tgt:
            if pos[0] != tgt[0]:
                pos = move((pos[0] + (1 if tgt[0] > pos[0] else -1), pos[1]))
            else:
                pos = move((pos[0], pos[1] + (1 if tgt[1] > pos[1] else -1)))
    while pos[0] < ncols + 2:
        pos = move((pos[0] + 1, pos[1]))
    steps += [pos] * HOLD
    return steps, eaten


def xy(c):
    return PAD + c[0] * STEP, TOP + c[1] * STEP


def render(cells, origin, pal):
    ncols = max(c[0] for c in cells) + 1
    lv = levels(cells)
    steps, eaten = path(cells, ncols)
    n = len(steps)
    dt = min(0.09, 40 / n)
    T = n * dt
    pct = lambda i: f"{100 * i / (n - 1):.3f}%"

    total = sum(cells.values())
    cum, eat_at, L = 0, {}, []
    weight = {s: cells[c] for s, c in eaten}
    for i in range(n):
        cum += weight.get(i, 0)
        L.append(3 + round(GROW * cum / max(total, 1)))
    for s, c in eaten:
        eat_at[c] = s
    nseg = 3 + GROW
    born = [0] * 3 + [next(i for i in range(n) if L[i] > j) for j in range(3, nseg)]

    keep = [i for i in range(n) if i in (0, n - 1) or
            (steps[i][0] - steps[i - 1][0], steps[i][1] - steps[i - 1][1]) !=
            (steps[i + 1][0] - steps[i][0], steps[i + 1][1] - steps[i][1])]
    css = ["@keyframes m{" + "".join(f"{pct(i)}{{transform:translate({xy(steps[i])[0]}px,{xy(steps[i])[1]}px)}}" for i in keep) + "}"]
    css.append(f".s{{animation:m {T:.2f}s linear infinite both}}")
    css.append(f".g,.f{{animation-duration:{T:.2f}s;animation-iteration-count:infinite;animation-timing-function:linear}}")
    body = []

    w, h = 2 * PAD + ncols * STEP, TOP + 7 * STEP + 22
    body.append(f'<text x="{PAD}" y="16" class="t" font-size="13" font-weight="600">{total:,} contributions since {origin + timedelta(min(7 * c[0] + c[1] for c in cells)):%B %Y}</text>')
    seen = None
    for col in range(ncols):
        d = origin + timedelta(7 * col)
        if d.day <= 7 and d.month != seen and col > 0:
            body.append(f'<text x="{PAD + col * STEP}" y="{TOP - 7}" class="t" font-size="10">{d:%b}</text>')
            seen = d.month
    for c in sorted(cells):
        x, y = xy(c)
        body.append(f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="2" fill="{pal["empty"]}"/>')
    for k, c in enumerate(sorted(eat_at)):
        x, y = xy(c)
        p = 100 * eat_at[c] / (n - 1)
        css.append(f"@keyframes e{k}{{0%,{p:.3f}%{{opacity:1}}{p + 0.01:.3f}%,100%{{opacity:0}}}}.e{k}{{animation-name:e{k}}}")
        body.append(f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="2" fill="{pal["levels"][lv[c]]}" class="f e{k}"/>')
    by, bw, bx = TOP + 7 * STEP + 8, ncols * STEP - GAP, PAD
    body.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="6" rx="3" fill="{pal["empty"]}"/>')
    for k, (st, c) in enumerate(eaten):
        cw = bw * cells[c] / max(total, 1)
        p = 100 * st / (n - 1)
        css.append(f"@keyframes a{k}{{0%,{p:.3f}%{{opacity:0}}{p + 0.01:.3f}%,100%{{opacity:1}}}}.a{k}{{animation-name:a{k}}}")
        body.append(f'<rect x="{bx:.2f}" y="{by}" width="{cw + 0.3:.2f}" height="6" fill="{pal["levels"][lv[c]]}" class="f a{k}"/>')
        bx += cw
    for j in reversed(range(nseg)):
        s = STEP - 1 - min(5, j * 0.18)
        o = (CS - s) / 2
        if j >= 3:
            p = 100 * born[j] / (n - 1)
            css.append(f"@keyframes b{j}{{0%,{p:.3f}%{{opacity:0}}{p + 0.01:.3f}%,100%{{opacity:1}}}}.b{j}{{animation-name:b{j}}}")
        cls = f' class="g b{j}"' if j >= 3 else ""
        body.append(f'<g class="s" style="animation-delay:{j * dt:.3f}s"><rect x="{o:.2f}" y="{o:.2f}" width="{s:.2f}" height="{s:.2f}" '
                    f'rx="{s * 0.35:.2f}" fill="{pal["snake"]}"{cls}/></g>')

    style = f"text{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}.t{{fill:{pal['text']}}}" + "".join(css)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f"<style>{style}</style>" + "".join(body) + "</svg>")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(out, exist_ok=True)
    counts, first = contributions()
    cells, origin = grid(counts, first)
    for suffix, pal in PALETTES.items():
        with open(os.path.join(out, f"github-snake{suffix}.svg"), "w") as f:
            f.write(render(cells, origin, pal))
