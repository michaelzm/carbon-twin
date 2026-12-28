"""HABITS and SUBJECTS, straight from the counts.

Expressions   what the person says far more often than everybody else
Frames        sentences with open slots ("was the * * ?", "mach mal ein *"): usage-based linguistics calls them the building blocks people recycle. Take their frames,
              fill the slots with something new, and you get a sentence they have never said but could have (the "traceback" studies: Lieven, Dabrowska, Koch and others)
Subjects      the words of their world
Manner and subject look alike in a frequency list; what tells them apart is how they are spread. "actually" turns up on any day, "invoice" on the two days it was about invoices.
Ideas         a table of subjects x frames. A pair that ought to have met, going by how often each occurs, but never has: that is what they have not thought of yet."""
import math
import re
from collections import Counter

from .voice import FRAME, SHARE, WORD, blank, place

SMALL = set("""a an the of to in on at and or is are was be it that this for with as der die das den dem des ein eine und oder ist sind war im in am an auf zu zum zur von mit für es sich
i you he she we they me my your ich du er sie wir mein dein mich mir dich dir it's its that's thats i'm im i've ive i'll we're you're youre out up down off over into from by than""".split())
HALF = 600                               # messages: something this far back counts half


def _spread(where, sizes, total):
    """1 = turns up on as many different days as chance would have it, near 0 = all on one day"""
    k = sum(where.values())
    chance = sum(1 - (1 - n / total) ** k for n in sizes.values())
    return len(where) / max(1e-6, chance)


def _count(rows, pieces):
    """rows: (text, day), newest last -> {piece: [weighted count, count, {day: count}]}"""
    out = {}
    for i, (t, day) in enumerate(rows):
        g = .5 ** ((len(rows) - 1 - i) / HALF)
        for x in pieces(t):
            e = out.setdefault(x, [0.0, 0, Counter()])
            e[0] += g; e[1] += 1; e[2][day] += 1
    return out


def phrases(t, most=4):
    out = set()
    for part in re.split(r"[.!?;:\n,()\"“”„]+", t.replace("’", "'")):
        w = WORD.findall(part)
        out |= {" ".join(w[i:i + n]) for n in range(1, most + 1) for i in range(len(w) - n + 1)}
    return out


def _crowd_share(voice, phrase):
    """at most this share of other people's messages contains the phrase"""
    w, share = phrase.split(), 1.0
    for form in (w, [x.lower() for x in w]):
        s = [SHARE[voice.crowd.raw[place("w" + x)]] for x in form] + [SHARE[voice.crowd.raw[place(f"b{a} {b}")]] for a, b in zip(form, form[1:])]
        share = min(s) if form is w else max(share, min(s))
    return share


def _best(value, most, overlap=lambda a, b: f" {a.lower()} " in f" {b.lower()} "):
    out = []
    for x in sorted(value, key=lambda x: -value[x]):
        if not any(overlap(x, y) or overlap(y, x) for y in out): out.append(x)
        if len(out) == most: break
    return out


def _mend(value, seen):
    """no torn phrases: if "nie im" is nearly always "nie im leben", then that is the expression"""
    for y in sorted((y for y in seen if " " in y and seen[y][1] >= 3), key=lambda y: y.count(" ")):
        parts = [x for x in {y.split(" ", 1)[1], y.rsplit(" ", 1)[0]} if x in value and seen[y][1] >= .7 * seen[x][1]]
        if not parts: continue
        best = max(parts, key=lambda x: (value[x], x))
        if y in value: value[y] = max(value[y], value[best])
        for x in parts:
            if y in value or x != best: del value[x]


def expressions(voice, rows, most=16):
    """-> [(expression, share of their messages)], the most typical first; no words of a subject"""
    if not voice.crowd or not rows: return []
    sizes, seen, value, total = Counter(d for _, d in rows), _count(rows, phrases), {}, len(rows)
    whole = sum(.5 ** (i / HALF) for i in range(total))
    for x, (g, k, days) in seen.items():
        w = [y.lower() for y in x.split()]
        if k < 3 or len(days) < 3 or set(w) <= SMALL or len(x) < 3 or (len(w) > 1 and (w[0] in SMALL and w[-1] in SMALL)): continue
        odds = (g + .2) / (whole + 20) / _crowd_share(voice, x)
        if odds > 3 and _spread(days, sizes, total) > (.55 if all(y in voice.crowd.common for y in w) else .75): value[x] = math.log(odds) * math.sqrt(g)
    _mend(value, seen)
    def core(x): w = set(x.lower().split()); return w - SMALL or w
    def same(a, b): return len(core(a) & core(b)) > .5 * min(len(core(a)), len(core(b)))          # "of course" and "course it", "guests can fly" and "can fly away"
    return [(x, seen[x][0] / whole) for x in _best(value, most, same)]


MEANING = set("""maybe perhaps probably possibly not no never none always almost only nearly about around more less most least again already still yet can could should must may might will would
vielleicht wahrscheinlich möglicherweise eventuell nicht nichts nie niemals kein keine keinen immer fast nur kaum etwa ungefähr mehr weniger wieder schon noch erst kann könnte soll sollte muss darf wird würde
now today tomorrow yesterday if unless else jetzt heute morgen gestern wenn falls sonst""".split())


# words that colour the tone and belong to no subject: only these are worth saying that somebody does without them
TONE = set("""please thanks thank hello hi hey sorry just really very actually basically simply however also well quite pretty maybe sure okay ok yes yeah great good nice kindly would could i'm think guess
bitte danke hallo hi hey sorry einfach wirklich sehr eigentlich grundsätzlich jedoch allerdings auch also mal ja doch halt eben gerne gern ok okay gut schön toll super vielleicht würde könnte glaube denke schon noch wohl""".split())


def avoided(voice, rows, most=6):
    """words of tone that this person hardly uses, although many messages gave the occasion"""
    if not voice.crowd: return []
    out, count = {}, Counter(w for t, _ in rows for w in {x.lower() for x in WORD.findall(t)})
    for w in voice.crowd.common:
        if w not in TONE: continue
        forms = [place("w" + x) for x in (w, w.capitalize())]
        crowd = sum(SHARE[voice.crowd.raw[p]] for p in forms)
        if len(rows) * crowd >= 6 and count[w] <= .15 * len(rows) * crowd: out[w] = crowd
    return sorted(out, key=lambda w: -out[w])[:most]


def frame_tokens(voice, t):
    return ["<"] + ["*" if x == "^" else x for x in FRAME.findall(blank(t, voice.crowd.common).lower())] + [">"]


def _frames(voice, t, most=5):
    w, out = frame_tokens(voice, t), set()
    for n in range(2, most + 1):
        for i in range(len(w) - n + 1):
            g = w[i:i + n]
            said = [x for x in g if x[0].isalpha()]
            if g[0] in "*#" or not said or not (g[-1][0].isalnum() or g[-1] in "*#?>"): continue
            if len(set(said) - SMALL) + .5 * len(set(said) & SMALL) >= 1.5 or (g[0] == "<" and n > 2 and set(said) - SMALL): out.add(" ".join(g))
    return out


def frames(voice, rows, most=16):
    """-> [(frame, share of their messages)]"""
    if not voice.crowd or not rows: return []
    sizes, total, value = Counter(d for _, d in rows), len(rows), {}
    seen = _count(rows, lambda t: _frames(voice, t))
    whole = sum(.5 ** (i / HALF) for i in range(total))
    for x, (g, k, days) in seen.items():
        if k < 3 or len(days) < 3: continue
        w = ["^" if y == "*" else y for y in x.split()]
        def share(w): return min([SHARE[voice.crowd.manner[place(f"b{a} {b}")]] for a, b in zip(w, w[1:])] + [SHARE[voice.crowd.manner[place(f"t{a} {b} {c}")]] for a, b, c in zip(w, w[1:], w[2:])])
        crowd = max(share([{"<": "<s>", ">": "</s>"}.get(y, y) for y in v]) for v in (x.split(), w, [w[0]] + [w[1][:1].upper() + w[1][1:]] + w[2:]))
        odds = (g + .2) / (whole + 20) / crowd
        if odds > 2.5 and _spread(days, sizes, total) > .5: value[x] = math.log(odds) * math.sqrt(g) * (1 + .3 * x.count("*") * (" * " in x[1:-1]))
    return [(x, seen[x][0] / whole) for x in _best(value, most, lambda a, b: f" {a} " in f" {b} ")]


def subjects(voice, rows, most=12, manner=()):
    """-> [word]: what occupies them, lately more than long ago; manner: expressions that are known to be a mere manner of speaking"""
    if not voice.crowd or not rows: return []
    seen, value = _count(rows, lambda t: {w for w in WORD.findall(t) if len(w) > 3 and "'" not in w and w.lower() not in voice.crowd.common}), {}
    sizes, total, pet = Counter(d for _, d in rows), len(rows), {w for x in manner for w in x.lower().split()}
    whole = sum(.5 ** (i / HALF) for i in range(len(rows)))
    for x, (g, k, days) in seen.items():
        if k < 3 or len(days) < 2 or x.lower() in pet: continue
        odds = (g + .2) / (whole + 20) / _crowd_share(voice, x)
        if odds > 3: value[x] = math.log(odds) * math.sqrt(g) * (1.6 - min(1, _spread(days, sizes, total)))         # a subject comes and goes in bursts
    return _best(value, most, lambda a, b: a.lower()[:6] == b.lower()[:6])


def pattern(frame):
    """finds a frame in a normal sentence"""
    w = frame.split()
    body = r"[\W_]+".join(r"[^\W_]+" if x in "*#" else re.escape(x) for x in w if x not in "<>" and (x in "*#" or x[0].isalpha()))
    return re.compile((r"\A\W*" if w[0] == "<" else r"(?<!\w)") + body + (r"\W*\Z" if w[-1] == ">" else r"(?!\w)"), re.I)


def unmet(voice, rows, most=8, manner=()):
    """-> [(subject, frame, messages about the subject, messages in the frame)]: pairs that never met although both are frequent"""
    texts = [t for t, _ in rows]
    about = {s: {i for i, t in enumerate(texts) if re.search(rf"(?<!\w){re.escape(s[:7])}", t, re.I)} for s in subjects(voice, rows, 14, manner)}
    built = {f: {i for i, t in enumerate(texts) if p.search(t)} for f, _ in frames(voice, rows, 24) for p in [pattern(f)]}
    cells = sorted(((len(a) * len(b), s, f) for s, a in about.items() for f, b in built.items() if len(b) >= 3 and not a & b), reverse=True)
    out, used = [], Counter()
    for _, s, f in cells:
        if used[s] < 2 and used[f] < 2: out.append((s, f, [texts[i] for i in sorted(about[s])[-3:]], [texts[i] for i in sorted(built[f])[-3:]])); used[s] += 1; used[f] += 1
        if len(out) == most: break
    return out
