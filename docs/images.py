"""Draws the pictures of the README, light and dark, from docs/demo.json (real answers for made-up people, see demo.py) and docs/measured.json (the tests).

    python3 docs/images.py            no packages needed
"""
import json
import re
import statistics
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))
import load  # noqa: E402,F401
from carbon_twin import learn  # noqa: E402

DEMO, MEASURED, OUT = json.loads((HERE / "demo.json").read_text()), json.loads((HERE / "measured.json").read_text()), HERE / "images"
W = 840
THEMES = {"light": {"card": "#f6f8fa", "line": "#d5dce3", "ink": "#191919", "soft": "#5f6670", "plain": "#e2e7ec", "twin": "#1f6fcb", "mark": "#1f6fcb", "faint": "#b9c2cb", "band": "#1f6fcb"},
          "dark": {"card": "#161b22", "line": "#30363d", "ink": "#efefef", "soft": "#9da5ae", "plain": "#2d333b", "twin": "#1f6feb", "mark": "#338ced", "faint": "#565e68", "band": "#338ced"}}
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', Helvetica, Arial, sans-serif"
WIDE = dict(zip(" !\"#$%&'()*+,-./0123456789:;?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz¿¡°·", (
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, *[556] * 10, 278, 278, 556, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722,
    667, 611, 722, 667, 944, 667, 667, 611, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 611, 333, 400, 278)))


def width(s, size, bold=False): return sum(WIDE.get(c, 1300 if ord(c) > 0x2500 else 556) for c in s) / 1000 * size * (1.18 if bold else 1.12)      # with room to spare: every device has its own font


def wrap(s, size, most, bold=False):
    out = []
    for part in filter(None, re.sub(r"(?<=\d) (?=%|°|km/h|gb|pm|uhr|grad)", "\u00a0", re.sub(r"\*\*|`", "", s), flags=re.I).split("\n")):
        line = ""
        for w in part.split(" "):
            if line and width(f"{line} {w}", size, bold) > most: out.append(line); line = w
            else: line = f"{line} {w}".strip()
        out.append(line)
    return out


class Pen:
    """collects shapes for one picture in one theme"""

    def __init__(self, theme): self.c, self.out = THEMES[theme], []
    def add(self, s): self.out.append(s); return self
    def text(self, x, y, s, size=18, fill="ink", weight=400, anchor="start"):
        return self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{self.c.get(fill, fill)}"' + (f' font-weight="{weight}"' if weight != 400 else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "") + f">{escape(s, False)}</text>")

    def lines(self, x, y, rows, size=18, fill="ink", step=1.36, **more):
        for i, r in enumerate(rows): self.text(x, y + i * size * step, r, size, fill, **more)
        return y + len(rows) * size * step

    def box(self, x, y, w, h, fill="card", r=16, line=None, more=""):
        return self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{self.c.get(fill, fill)}"' + (f' stroke="{self.c[line]}"' if line else "") + f"{more}/>")

    def bubble(self, x, y, s, most, size=18, kind="twin", right=False):
        """a speech bubble around the text; x is its left edge (or the right one) -> lower edge"""
        rows = wrap(s, size, most - 32); w, h = min(most, max(width(r, size) for r in rows) + 32), len(rows) * size * 1.36 + 21
        x0, a, b = (x - w, 16, 5) if right else (x, 5, 16)
        line = f' stroke="{self.c["faint"]}"' if kind == "empty" else ""
        self.add(f'<path d="M{x0 + 16:g} {y:g}h{w - 32:g}a16 16 0 0 1 16 16v{h - 16 - b:g}a{b} {b} 0 0 1 -{b} {b}h-{w - a - b:g}a{a} {a} 0 0 1 -{a} -{a}v-{h - 16 - a:g}a16 16 0 0 1 16 -16z" fill="{"none" if kind == "empty" else self.c[kind]}"{line}/>')
        self.lines(x0 + 16, y + 10 + size * .98, rows, size, "#ffffff" if kind == "twin" else "ink")
        return y + h

    def chips(self, x, y, items, most, size=15, kind="line"):
        """small labels in rows -> lower edge"""
        at = x
        for s in items:
            w = width(s, size) + 20
            if at > x and at + w > x + most: at, y = x, y + size + 19
            self.box(at, y, w, size + 13, "none", 14, "faint" if kind == "line" else "mark").text(at + w / 2, y + size + 4, s, size, "ink", anchor="middle"); at += w + 7
        return y + size + 13

    def logo(self, x, y, k=1.0):
        """a speech bubble and its carbon copy"""
        b = "M10 0h36a10 10 0 0 1 10 10v20a10 10 0 0 1 -10 10h-24l-12 11v-11a10 10 0 0 1 -10 -10v-20a10 10 0 0 1 10 -10z"
        return self.add(f'<g transform="translate({x:g} {y:g}) scale({k:g})"><path d="{b}" fill="none" stroke="{self.c["ink"]}" stroke-width="3" stroke-linejoin="round"/><g transform="translate(15 14)"><path d="{b}" fill="{self.c["twin"]}"/>'
                        f'<path d="M13 14h30M13 25h19" stroke="#fff" stroke-width="4" stroke-linecap="round"/></g></g>')

    def save(self, name, h, title, style="", w=W):
        theme = next(k for k, v in THEMES.items() if v is self.c)
        (OUT / f"{name}-{theme}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:g}" width="{w}" height="{h:g}" font-family="{FONT}" role="img" aria-label="{escape(title)}">'
                                                 + (f"<style>{style}</style>" if style else "") + "\n" + "\n".join(self.out) + "\n</svg>\n", encoding="utf-8")


def short(look):
    """the measured look in a few words, for the small labels"""
    out = []
    for h in look:
        if m := re.match(r"usually (\d+ to \d+) words", h): out.append(m[1] + " words")
        elif h.startswith("starts with a small"): out.append("small letters")
        elif h.startswith("everything in small"): out.append("all small letters")
        elif h.startswith("no full stop"): out.append("no full stop at the end")
        elif h.startswith("dont, thats"): out.append("dont, thats")
        elif h.startswith("no ¿"): out.append("no ¿")
        elif h.startswith("hardly any commas"): out.append("few commas")
        elif m := re.match(r"emojis like (\S+)", h): out.append(m[1])
        elif h.startswith("never an emoji"): out.append("no emoji")
        elif h.startswith("ich hab"): out.append("ich hab, ich mach")
    return out


def person(p, x, y, w, name, question, ask=False, note=""):
    """one person: what was learned, and the answer of their twin -> lower edge of the contents"""
    d = DEMO["people"][name]
    p.text(x + 22, y + 36, name, 23, weight=700).text(x + w - 22, y + 35, note or f"{d['messages']} messages", 15, "soft", anchor="end")
    at = y + 48
    for label, items in (("Words", d["words"]), ("Look", short(d["look"]))):
        if items: p.text(x + 22, at + 22, label, 15, "soft", 600); at = p.chips(x + 82, at + 2, items, w - 98) + 8
    if ask: at = p.bubble(x + w - 22, at + 16, DEMO["questions"][d["language"]][question][0], w - 90, 17, "empty", True)
    return p.bubble(x + 22, at + 16, d["answers"][question], w - 44, 18)


def hero(p):
    q, names, each = 0, ["Kim", "Tom", "Eleanor", "Sam"], 3.6
    p.logo(40, 58, 1.35).text(38, 196, "Carbon Twin", 52, weight=750).text(40, 236, "Your agent, in your words.", 25, "ink")
    p.lines(40, 286, ["Learns how you write from your chats,", "tests itself every day,", "forgets what you stop doing."], 18, "soft", 1.5)
    x, w = 424, 392
    y = p.bubble(x + w, 26, DEMO["questions"]["en"][q][0], w, 18, "empty", True)
    p.text(x + 4, y + 32, "Without Carbon Twin", 15, "soft", 600); y = p.bubble(x, y + 41, DEMO["without"]["en"][q], w, 18, "plain") + 32
    low = y
    for i, n in enumerate(names):
        p.add(f'<g class="p" style="animation-delay:{i * each - .5:g}s"' + (' id="first"' if not i else "") + ">").text(x + 4, y, f"{n}\u2019s twin", 15, "mark", 700)
        low = max(low, p.bubble(x, y + 9, DEMO["people"][n]["answers"][q], w, 18)); p.add("</g>")
    h = low + 26
    p.out.insert(0, f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1:g}" rx="18" fill="{p.c["card"]}" stroke="{p.c["line"]}"/>')
    total, on = len(names) * each, 100 / len(names)
    p.save("hero", h, "Carbon Twin: your agent, in your words. The same question, answered without and with the twin of four made-up people.",
           f"@keyframes s{{0%{{opacity:0;transform:translateY(8px)}}2.5%{{opacity:1;transform:none}}{on - 1.5:g}%{{opacity:1}}{on:g}%{{opacity:0}}100%{{opacity:0}}}}.p{{opacity:0;animation:s {total:g}s infinite}}#first{{opacity:1}}"
           "@media (prefers-reduced-motion:reduce){.p{animation:none}}")


def voices(p):
    q, y = 1, 96
    p.text(4, 24, "The question", 15, "soft", 600).bubble(0, 34, DEMO["questions"]["en"][q][0], 400, 18, "empty")
    p.text(236, 24, "What the agent found", 15, "soft", 600).lines(236, 50, wrap(DEMO["questions"]["en"][q][1].removeprefix("backup: "), 17, 590), 17)
    w = (W - 20) / 2
    for row in (("Kim", "Tom"), ("Eleanor", "Sam")):
        at = len(p.out)
        low = max(person(p, k * (w + 20), y, w, n, q) for k, n in enumerate(row)) + 22
        for k in range(2): p.out.insert(at, f'<rect x="{k * (w + 20) + .5:g}" y="{y + .5:g}" width="{w - 1:g}" height="{low - y - 1:g}" rx="18" fill="{p.c["card"]}" stroke="{p.c["line"]}"/>')
        y = low + 20
    p.save("voices", y - 20, "One question, one set of facts, four made-up people: what the twin learned about each of them and how it answers.")


def world(p):
    w = (W - 20) / 2
    low = max(person(p, k * (w + 20), 0, w, n, 0, True, note) for k, (n, note) in enumerate((("Lucía", "Spanish, 56 messages"), ("Jo", "German, 48 messages")))) + 22
    for k in range(2): p.out.insert(0, f'<rect x="{k * (w + 20) + .5:g}" y=".5" width="{w - 1:g}" height="{low - 1:g}" rx="18" fill="{p.c["card"]}" stroke="{p.c["line"]}"/>')
    p.save("world", low, "The same in Spanish and in German, with two more made-up people.")


def loop(p):
    real, average = next(x for x in DEMO["people"]["Kim"]["average"] if x[0].startswith("five??"))
    w, h, gap = 366, 190, W - 2 * 366
    spots = [(0, 0), (w + gap, 0), (w + gap, h + 74), (0, h + 74)]
    heads = ["1  You write", "2  An average person writes", "3  The difference is a bet", "4  Your next messages decide"]
    for (x, y), t in zip(spots, heads): p.box(x + .5, y + .5, w - 1, h, "card", 18, "line").text(x + 22, y + 37, t, 18.5, weight=700)
    p.bubble(22, 58, real, w - 44, 19); p.bubble(w + gap + 22, 58, average, w - 44, 19, "plain")
    p.text(22, h - 24, "As always, in the chat with your agent.", 17, "soft").text(w + gap + 22, h - 24, "Your own model writes this version.", 17, "soft")
    x, y = spots[2]; at = p.chips(x + 22, y + 58, ["ngl", "kinda", "thats", "small letters"], w - 44, 17, "mark")
    p.lines(x + 22, at + 30, ["What both would say is ordinary.", "What only you say might be you."], 17, "soft")
    x, y = spots[3]
    p.add(f'<path d="M{x + 25} {y + 74}l6 7 12 -14" fill="none" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>').lines(x + 56, y + 79, ["It shows up again: it stays, and", "your agent starts using it."], 17)
    p.add(f'<path d="M{x + 27} {y + 131}l12 12m0 -12l-12 12" stroke="{p.c["soft"]}" stroke-width="3" stroke-linecap="round"/>').lines(x + 56, y + 143, ["Everybody does it, or you stopped:", "it is forgotten."], 17)
    head = lambda x, y, dx, dy: f'<path d="M{x + 7 * dy - 9 * dx} {y + 7 * dx - 9 * dy}L{x} {y}L{x - 7 * dy - 9 * dx} {y - 7 * dx - 9 * dy}" fill="none" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    def arrow(x1, y1, x2, y2):
        dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        p.add(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round"/>').add(head(x2, y2, dx, dy))
    m = h + 37
    arrow(w + 24, h / 2, W - w - 24, h / 2); arrow(W - w / 2, h + 16, W - w / 2, h + 58); arrow(W - w - 24, 1.5 * h + 74, w + 24, 1.5 * h + 74); arrow(w / 2, h + 58, w / 2, h + 16)
    p.text(w / 2 + 20, m + 6, "every day again", 17, "soft")
    p.save("loop", 2 * h + 75, "How it learns: you write, an average person would write it differently, the difference is a bet, your next messages decide whether it stays.")


def likeness(p):
    runs = MEASURED["likeness"]; dots = [(i, v) for r in runs for i, v in enumerate([x for x in r if x is not None], 1)]
    values = [v for _, v in dots]; inside = sum(.8 <= v <= 1.2 for v in values); last = max(i for i, _ in dots)
    left, right, top, base = 66, W - 176, 84, 400
    X, Y = (lambda i: left + 50 + (i - 1) * (right - left - 90) / (last - 1)), (lambda v: base - v * (base - top) / 2.2)
    p.text(0, 24, "Does the twin sound like the person?", 21, weight=700).text(0, 50, f"Every dot is a test with one of {sum(any(x is not None for x in r) for r in runs)} strangers, on messages the twin had not seen.", 16, "soft")
    p.add(f'<rect x="{left}" y="{Y(1.2):g}" width="{right - left}" height="{Y(.8) - Y(1.2):g}" fill="{p.c["band"]}" opacity=".13"/>')
    for v in (0, .5, 1, 1.5, 2): p.add(f'<path d="M{left} {Y(v):g}H{right}" stroke="{p.c["line"]}"/>').text(left - 10, Y(v) + 5, f"{v:.0%}", 15, "soft", anchor="end")
    p.add(f'<path d="M{left} {Y(1):g}H{right}" stroke="{p.c["soft"]}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    for y, a, b in ((Y(1), "The person", "100%"), (Y(0), "Average person", "0%")): p.text(right + 12, y - 2, a, 16, weight=600).text(right + 12, y + 18, b, 15, "soft")
    p.text(right + 12, Y(2) + 5, "Overdone", 16, "soft")
    for i in range(1, last + 1):
        placed = []
        for v in sorted(v for k, v in dots if k == i):                       # dots that would overlap move aside
            dx = next(d for d in (0, 13, -13, 26, -26, 39, -39) if all(abs(Y(v) - y) > 12 or abs(d - x) > 12 for x, y in placed)); placed.append((dx, Y(v)))
            p.add(f'<circle cx="{X(i) + dx:g}" cy="{Y(v):g}" r="6" fill="{p.c["mark"]}" stroke="{p.c["page"] if "page" in p.c else "none"}" stroke-width="2"/>')
        p.text(X(i), base + 24, ("1st", "2nd", "3rd")[i - 1] if i < 4 else f"{i}th", 15, "soft", anchor="middle")
    p.text((left + right) / 2, base + 50, "test of the same person", 15, "soft", anchor="middle")
    p.lines(0, base + 86, [f"{len(values)} tests, median {statistics.median(values):.0%}. {inside} of them lie in the blue band between 80 and 120%.", "Later tests exist only for people who wrote more."], 16, "soft")
    p.save("likeness", base + 118, f"{len(values)} tests with strangers: median likeness {statistics.median(values):.0%}, {inside} of them between 80 and 120 percent.")


def life(p):
    """the plugin's own scoring, fed with a habit that is dropped after ten days and with a wrong guess"""
    def run(signs):
        out, points = [0.0], 0.0
        for s in signs:
            points = min(learn.TOP, points * learn.FADE + learn.Learner.bet(*s, 24)); out.append(points)
            if points <= -1 or (points < learn.DROP and len(out) > 6): break
        return out
    habit, guess, stop = run([(3, 0, 0)] * 10 + [(0, 0, 0)] * 40), run([(1, 3, 0)] * 9), 10
    left, right, top, base, days = 40, W - 150, 84, 384, len(habit) + 1
    X, Y = (lambda d: left + d * (right - left) / days), (lambda v: base - 56 - v * (base - 56 - top) / 8.4)
    p.text(0, 24, "The life of a habit", 21, weight=700).text(0, 50, "Points of a trait, one round of learning a day. Simulated with the plugin\u2019s own scoring.", 16, "soft")
    for v in (0, 2, 4, 6, 8): p.add(f'<path d="M{left} {Y(v):g}H{right}" stroke="{p.c["line"]}"/>').text(left - 10, Y(v) + 5, str(v), 15, "soft", anchor="end")
    for v, t in ((learn.USE, "used from 2 on"), (learn.DROP, "forgotten below 1")): p.add(f'<path d="M{left} {Y(v):g}H{right}" stroke="{p.c["soft"]}" stroke-width="1.5" stroke-dasharray="6 4"/>').text(right + 10, Y(v) + 5, t, 15, "soft")
    path = lambda run: "M" + "L".join(f"{X(d):.1f} {Y(v):.1f}" for d, v in enumerate(run))
    p.add(f'<path d="{path(guess)}" fill="none" stroke="{p.c["faint"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>').add(f'<path d="{path(habit)}" fill="none" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    use = next(d for d, v in enumerate(habit) if v >= learn.USE)
    for d, v, c in ((0, 0, "mark"), (use, habit[use], "mark"), (stop, habit[stop], "mark"), (len(habit) - 1, habit[-1], "mark"), (len(guess) - 1, guess[-1], "faint")): p.add(f'<circle cx="{X(d):.1f}" cy="{Y(v):.1f}" r="6" fill="{p.c[c]}"/>')
    p.text(X(use) + 14, Y(habit[use]) + 12, f"day {use}: proven, in use", 16, weight=600).text(X(stop) + 14, Y(habit[stop]) - 6, f"day {stop}: you stop doing it", 16, weight=600)
    p.text(X(len(habit) - 1), Y(0) + 24, f"day {len(habit) - 1}: forgotten", 16, weight=600, anchor="middle").text(X(len(guess) - 1) + 14, Y(guess[-1]) + 6, "a wrong guess: everybody does that, so it goes", 16, "soft")
    for d in range(0, days + 1, 5): p.text(X(d), base + 22, f"day {d}" if d else "0", 15, "soft", anchor="middle")
    p.save("life", base + 34, f"A trait is used from day {use}, the person drops the habit on day {stop}, on day {len(habit) - 1} it is forgotten.")


def numbers(p):
    tiles = MEASURED["tiles"]; w = (W - 14 * (len(tiles) - 1)) / len(tiles)
    for i, (value, label) in enumerate(tiles):
        x = i * (w + 14); p.box(x + .5, .5, w - 1, 137, "card", 16, "line").text(x + 18, 54, value, 29, weight=700).lines(x + 18, 84, wrap(label, 15, w - 32), 15, "soft", 1.3)
    p.save("numbers", 138, ". ".join(f"{v}: {t}" for v, t in tiles))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    THEMES["light"]["page"], THEMES["dark"]["page"] = "#ffffff", "#0d1117"
    for theme in THEMES:
        for draw in (hero, voices, world, loop, likeness, life, numbers): draw(Pen(theme))
    print("written:", ", ".join(sorted(f.name for f in OUT.glob("*.svg"))))
