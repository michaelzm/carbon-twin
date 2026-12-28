"""Draws the pictures of the README, light and dark, from docs/demo.json (real answers for made-up people, see demo.py) and docs/measured.json (the tests).

    python3 docs/images.py            all of them; or only some: images.py curve loop. No packages needed
"""
import json
import re
import math
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEMO, MEASURED, OUT = json.loads((HERE / "demo.json").read_text()), json.loads((HERE / "measured.json").read_text()), HERE / "images"
W = 840
THEMES = {"light": {"card": "#f6f8fa", "line": "#d5dce3", "ink": "#191919", "soft": "#5f6670", "plain": "#e2e7ec", "twin": "#1f6fcb", "mark": "#1f6fcb", "faint": "#b9c2cb", "band": "#1f6fcb", "a": "#257de0", "b": "#f47230", "c": "#00b894"},
          "dark": {"card": "#161b22", "line": "#30363d", "ink": "#efefef", "soft": "#9da5ae", "plain": "#2d333b", "twin": "#1f6feb", "mark": "#338ced", "faint": "#565e68", "band": "#338ced", "a": "#338ced", "b": "#e76624", "c": "#00a888"}}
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
        if "\n" in s and kind == "twin":                    # several messages: one bubble each
            for part in s.split("\n"): y = self.bubble(x, y, part, most, size, kind, right) + 5
            return y - 5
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
    q, names, each = 3, ["Kim", "Tom", "Eleanor", "Sam"], 3.6
    p.logo(40, 58, 1.35).text(38, 196, "Carbon Twin", 52, weight=750).text(40, 236, "Your agent, in your words.", 25, "ink")
    p.lines(40, 286, ["Learns how you write and think,", "gets better with every message,", "and proves it on the next one."], 18, "soft", 1.5)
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
    w, h, gap = 366, 196, W - 2 * 366
    spots = [(0, 0), (w + gap, 0), (w + gap, h + 74), (0, h + 74)]
    heads = ["1  You write", "2  It guesses before it learns", "3  It learns, one small step", "4  The next answer uses it"]
    for (x, y), t in zip(spots, heads): p.box(x + .5, y + .5, w - 1, h, "card", 18, "line").text(x + 22, y + 37, t, 18.5, weight=700)
    p.bubble(22, 58, "five?? ngl thats kinda wild", w - 44, 19); p.lines(22, h - 46, ["As always, in the chat with", "your agent."], 17, "soft")
    x, y = spots[1]; at = p.chips(x + 22, y + 56, ["you", "one of nine strangers"], w - 44, 17, "mark")
    p.lines(x + 22, at + 34, ["Every message is a test it cannot", "cheat in. That is how you can see", "whether it really knows you."], 17, "soft")
    x, y = spots[2]
    for i, (a, b) in enumerate((("Voice", "131,072 weights, a few move"), ("Moves", "jokes, asks why, contradicts"), ("Moments", "what was said, what you said"), ("Habits", "your phrases, your subjects"))): p.text(x + 22, y + 74 + i * 29, a, 16, weight=700).text(x + 112, y + 74 + i * 29, b, 15.5, "soft")
    x, y = spots[3]
    p.lines(x + 22, y + 74, ["What you would look at first, then", "the matrix: how you said something", "like it. Drafts, a vote, two checks."], 17); p.text(x + 22, y + h - 22, "The facts stay what they are.", 17, "soft")
    head = lambda x, y, dx, dy: f'<path d="M{x + 7 * dy - 9 * dx} {y + 7 * dx - 9 * dy}L{x} {y}L{x - 7 * dy - 9 * dx} {y - 7 * dx - 9 * dy}" fill="none" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    def arrow(x1, y1, x2, y2):
        dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        p.add(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{p.c["mark"]}" stroke-width="3" stroke-linecap="round"/>').add(head(x2, y2, dx, dy))
    m = h + 37
    arrow(w + 24, h / 2, W - w - 24, h / 2); arrow(W - w / 2, h + 16, W - w / 2, h + 58); arrow(W - w - 24, 1.5 * h + 74, w + 24, 1.5 * h + 74); arrow(w / 2, h + 58, w / 2, h + 16)
    p.text(w / 2 + 20, m + 6, "with every message", 17, "soft")
    p.save("loop", 2 * h + 75, "How it learns: you write, it guesses whether that was you or a stranger, it learns one small step, the next answer uses it.")


def matrix(p):
    """how the pen finds its examples, with made-up messages"""
    reply = "The washing machine is done. Shall I remind you again in ten minutes?"
    words = ["washing", "machine", "done", "remind", "again", "ten", "minutes"]
    rows = [("The washing machine is very loud.", "washing machine is so loud"), ("I will remind you in ten minutes.", "ill poke u in ten"), ("The dishwasher is done.", "dishwashers done lol"),
            ("Shall I try it again?", "want me to try again"), ("The printer has run out of paper.", "printer outta paper"), ("I am on the train now.", "on the train rn")]
    own = [set(re.findall(r"[a-z]+", a.lower())) for a, _ in rows]
    rare = {w: math.log(1 + len(rows) / (1 + sum(w in o for o in own))) for w in words}
    fit = [sum(rare[w] ** 2 for w in words if w in o) for o in own]; best = sorted(range(len(rows)), key=lambda i: -fit[i])[:3]
    p.text(0, 24, "The matrix: how did you say something like this last time?", 21, weight=700)
    p.text(0, 58, "What your agent wants to say", 15, "soft", 600); y = p.bubble(0, 68, reply, 620, 18, "plain")
    x0, cell, top = 300, 33, y + 92
    p.text(0, top - 10, "Your messages, said formally", 15, "soft", 600).text(x0 + len(words) * cell + 22, top - 10, "What you really typed", 15, "soft", 600)
    for k, w in enumerate(words): p.add(f'<text x="{x0 + k * cell + 13}" y="{top - 10}" font-size="14.5" fill="{p.c["ink"]}" transform="rotate(-52 {x0 + k * cell + 13} {top - 10})">{w}</text>')
    for i, (formal, typed) in enumerate(rows):
        at, on = top + i * 42, i in best
        p.text(0, at + 24, formal, 14.5, "ink" if on else "soft")
        for k, w in enumerate(words):
            one = w in own[i]
            p.box(x0 + k * cell + 1.5, at + 3, cell - 4, 30, "twin" if one else "plain", 6).text(x0 + k * cell + cell / 2, at + 23, "1" if one else "0", 14, "#ffffff" if one else "soft", 700 if one else 400, "middle")
        p.bubble(x0 + len(words) * cell + 22, at + 1, typed, W - x0 - len(words) * cell - 22, 14.5, "twin" if on else "plain")
    y = top + len(rows) * 42 + 34
    p.lines(0, y, ["The best matches become examples.", "The model writes six drafts from them.", "The one the others agree with wins,", "if it still says the same."], 16.5, "soft", 1.45)
    p.text(x0 + 30, y - 4, "What reaches you", 15, "mark", 700); low = p.bubble(x0 + 30, y + 8, "washing machines done\nwant me to poke u again in ten?", 420, 18)
    p.save("matrix", max(low, y + 84) + 8, "The matrix: one row for every message, one column for every word, a 1 where the word is in the message. The rows that share the rarest words with the reply show how you said it last time.")


def curve(p):
    rows = [dict(r, points=[q for q in r["points"] if q[2] >= 4]) for r in MEASURED["curve"]]; rows = [r for r in rows if len(r["points"]) >= 4]
    left, right, top, base = 54, W - 250, 112, 424
    X, Y = (lambda n: left + 16 + math.log10(n / 10) * (right - left - 32) / math.log10(300)), (lambda v: base - v * (base - top) / .9)
    p.text(0, 24, "The more it has read, the better it knows somebody", 21, weight=700)
    p.lines(0, 50, ["Ten messages, one by the person and nine by others in a very similar moment.", f"How often does it find the right one? {sum(r['people'] for r in rows)} strangers, on messages it had never seen."], 16, "soft")
    for v in (0, .2, .4, .6, .8): p.add(f'<path d="M{left} {Y(v):g}H{right}" stroke="{p.c["line"]}"/>').text(left - 10, Y(v) + 5, f"{v:.0%}", 15, "soft", anchor="end")
    p.add(f'<path d="M{left} {Y(.1):g}H{right}" stroke="{p.c["soft"]}" stroke-width="1.5" stroke-dasharray="6 4"/>').text(right + 14, Y(.1) + 5, "guessing: 10%", 15, "soft")
    for n in (10, 30, 100, 300, 1000, 3000): p.text(X(n), base + 24, f"{n:,}", 15, "soft", anchor="middle")
    p.text((left + right) / 2, base + 50, "messages of the person it has learned from", 15, "soft", anchor="middle")
    for r, c in zip(rows, "abc"):
        p.add(f'<path d="M{"L".join(f"{X(n):.1f} {Y(v):.1f}" for n, v, _ in r["points"])}" fill="none" stroke="{p.c[c]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
        for n, v, _ in r["points"]: p.add(f'<circle cx="{X(n):.1f}" cy="{Y(v):.1f}" r="5" fill="{p.c[c]}" stroke="{p.c["page"]}" stroke-width="2"/>')
        n, v, _ = r["points"][-1]; p.text(X(n), Y(v) + (24 if c == "b" else -13), f"{v:.0%}", 16, weight=700, anchor="middle")
    y = Y(.86)
    for r, c in zip(rows, "abc"):
        a, b = r["name"].split(", "); p.add(f'<path d="M{right + 14} {y - 5:g}h22" stroke="{p.c[c]}" stroke-width="2.5" stroke-linecap="round"/><circle cx="{right + 25}" cy="{y - 5:g}" r="5" fill="{p.c[c]}"/>').text(right + 44, y, a.replace("People writing to", "Writing to").replace("People in", "In"), 15, weight=600).text(right + 44, y + 19, f"{b}, {r['people']} people", 15, "soft")
        y += 50
    p.save("curve", base + 64, "Learning curve: " + "; ".join(f"{r['name']}: " + ", ".join(f"{n} messages {v:.0%}" for n, v, _ in r["points"]) for r in rows) + ". Guessing: 10%.")


def minds(p):
    """what sets the four apart, counted and compared with the norm: more often to the right, less often to the left, twice and half are equally far"""
    names, w = ["Kim", "Tom", "Eleanor", "Sam"], (W - 20) / 2
    of = {n: sorted(DEMO["people"][n]["ways"][:3] + [x for x in DEMO["people"][n]["rarely"] if x[1] > 0][:3], key=lambda x: -x[1]) for n in names}
    far = max(abs(math.log2(f)) for some in of.values() for _, f in some)
    p.text(0, 24, "How they think, compared with 4,340 other people", 21, weight=700).text(0, 50, "How many times as often as usual, after 56 messages. Only what clearly sets somebody apart.", 16, "soft")
    y = 72
    for pair in (names[:2], names[2:]):
        h = 62 + 46 * max(1, *(len(of[n]) for n in pair))
        for i, n in enumerate(pair):
            x = i * (w + 20); mid = x + w * .45; room = w * .45 - 70
            p.box(x + .5, y + .5, w - 1, h, "card", 18, "line").text(x + 22, y + 36, n, 20, weight=700)
            for j, (what, f) in enumerate(of[n]):
                at, long = y + 66 + 46 * j, max(6, room * abs(math.log2(f)) / far); up = f >= 1; s = 1 if up else -1
                p.text(x + 22, at, what, 15.5).add(f'<path d="M{mid:g} {at + 5}v20" stroke="{p.c["faint"]}" stroke-width="1.5"/>')
                p.add(f'<path d="M{mid + s:g} {at + 8}h{s * (long - 4):g}a4 4 0 0 {int(up)} {4 * s} 4v6a4 4 0 0 {int(up)} {-4 * s} 4h{-s * (long - 4):g}z" fill="{p.c["a" if up else "b"]}"/>')
                p.text(mid + s * (long + 9), at + 20, f"{f:g}\u00d7", 15.5, weight=700, anchor="start" if up else "end")
        y += h + 20
    p.save("minds", y - 19, "What sets the four made-up people apart: " + "; ".join(f"{n}: " + ", ".join(f"{a} {f:g} times as often as others" for a, f in of[n]) for n in names) + ".")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    THEMES["light"]["page"], THEMES["dark"]["page"] = "#ffffff", "#0d1117"
    for theme in THEMES:
        for draw in (hero, voices, world, minds, loop, matrix, curve):
            if not sys.argv[1:] or draw.__name__ in sys.argv[1:]: draw(Pen(theme))
    print("written:", ", ".join(sorted(f.name for f in OUT.glob("*.svg"))))
