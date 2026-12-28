"""THE VOICE: a small model of one person that learns with every message, one step at a time, and is never trained again from the start.

A message is cut into pieces: runs of 1 to 5 characters, words, pairs of words. Every piece has a fixed place in a table with 131,072 entries (a hash).
How much a text sounds like the person is a sum over its places, a few hundred look-ups. Two learners share the places and vote together:

  the counter   how often this person uses a piece / how often everybody else does, the likelihood ratio that forensic linguists tell authors apart with
                (LambdaG, Nini et al. 2025). It starts as the crowd and grows out of it: the better one in the first hundred messages
  the learner   one step of logistic regression (Adagrad) per message: this one is theirs, these eight of strangers are not, and the places they differ in move a
                little. The better one from then on. Its weights fade slowly, half in 700 messages, so what somebody stops doing is forgotten

Both take the same effort for the tenth message and the ten thousandth. Every message counts twice: `raw` hears everything, `manner` hears it with the words of its
subject blanked out ("can you * the * ?"), so that the twin learns how somebody speaks and not only what about.

Before it learns from a message it guesses: is this the person or a stranger? That is the test, on every message, for free (`hears`, engine.Twin.ear)."""
import json
import math
import re
import zlib
from array import array
from bisect import bisect_left
from pathlib import Path

SIZE, LONG = 1 << 16, 600                # places for one way of hearing · characters that count per message
PRIOR, FULL, VOTE = 300, 16000, .5       # the counter: the crowd weighs as much as this many messages · then everything is halved · its vote against the learner's 1
RATE, AGAINST, FADE = .3, 8, .999        # the learner: size of a step · strangers per message · what is left of every weight after one more message
RULER = 300                              # strangers it never learns from: they show what a stranger sounds like
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
PIECE = re.compile(r"([^\W\d_]+(?:['’][^\W\d_]+)*)|(\d+)|([^\w\s]+|_+)|(\s+)")
TOKEN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d|[^\w\s]")
FRAME = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|[*^#]|[.,!?;:…]+")


def place(piece): return zlib.crc32(piece.encode()) & (SIZE - 1)
def tidy(t): return re.sub(r"\s+", " ", t.strip())[:LONG]


def blank(t, common):
    """every word outside the most common ones becomes * (^ with a capital), every number #: what is left is how it is said"""
    out = []
    for m in PIECE.finditer(t[:LONG]):
        if m[1]: out.append(m[1] if m[1].lower() in common else "*" if m[1][0].islower() else "^")
        else: out.append("#" if m[2] else m[3] or " ")
    return "".join(out)


def raw(t):
    x = "\x02" + tidy(t) + "\x03"
    w = TOKEN.findall(t[:LONG])
    return {place(p) for p in {x[i:i + n] for n in range(1, 6) for i in range(len(x) - n + 1)} | {"w" + a for a in w} | {f"b{a} {b}" for a, b in zip(w, w[1:])}}


def manner(t, common):
    b = blank(t, common)
    x, w = "\x02" + tidy(b) + "\x03", ["<s>", *FRAME.findall(b), "</s>"]
    return {place(p) for p in {x[i:i + n] for n in range(1, 6) for i in range(len(x) - n + 1)} | {"w" + a for a in w} | {f"b{a} {b}" for a, b in zip(w, w[1:])}
            | {f"t{a} {b} {c}" for a, b, c in zip(w, w[1:], w[2:])}}


class Crowd:
    """how everybody else writes in one language: two tables and the most common words, counted once (tools/crowd.py) and shipped with the plugin"""
    known = {}

    def __new__(cls, lang):
        if lang not in cls.known:
            file, me = Path(__file__).parent / "crowd" / f"{lang}.bin", None
            if file.is_file():
                head, _, tables = file.read_bytes().partition(b"\n")
                me = super().__new__(cls); me.about = json.loads(head); me.common = frozenset(me.about["common"])
                me.raw, me.manner = tables[:SIZE], tables[SIZE:2 * SIZE]
            cls.known[lang] = me
        return cls.known[lang]


STEP = 12                                # the crowd's numbers are stored as one byte: -log(share) in twelfths
SHARE = [math.exp(-b / STEP) for b in range(256)]
LOG = math.log


def spread(xs):
    """mean and deviation"""
    m = sum(xs) / max(1, len(xs))
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs))) or 1.0


def pack(rows):
    """messages as places -> bytes: the gaps between the places, low bytes first, then high bytes, compressed. No text"""
    rows = [sorted(p % SIZE for p in r if p // SIZE == half) for r in rows for half in (0, 1)]
    gaps = [b - a for r in rows for a, b in zip([0] + r, r)]
    sizes = b"".join(len(r).to_bytes(2, "little") for r in rows)
    return zlib.compress(len(rows).to_bytes(4, "little") + sizes + bytes(g & 255 for g in gaps) + bytes(min(255, g >> 8) for g in gaps), 9)


def unpack(data):
    data = zlib.decompress(data)
    n = int.from_bytes(data[:4], "little")
    sizes, at = [int.from_bytes(data[4 + 2 * i:6 + 2 * i], "little") for i in range(n)], 4 + 2 * n
    total, out, k = sum(sizes), [], 0
    for size in sizes:
        place, row = 0, array("i")
        for low, high in zip(data[at + k:at + k + size], data[at + total + k:at + total + k + size]): place += low | high << 8; row.append(place)
        out.append(row); k += size
    return [a + array("i", [SIZE + p for p in b]) for a, b in zip(out[::2], out[1::2])]


def strangers(lang, known={}):
    """a few thousand messages of other people, only as places: crowd/<language>.people"""
    if lang not in known:
        file = Path(__file__).parent / "crowd" / f"{lang}.people"
        known[lang] = unpack(file.read_bytes()) if file.is_file() else []
    return known[lang]


class Voice:
    """one person in one language"""
    def __init__(self, lang, state=None):
        """state: what `state()` gave back"""
        self.lang, self.crowd, others = lang, Crowd(lang), strangers(lang)
        self.ruler, self.others = others[:RULER], others[RULER:]
        rest, weights, force, counts = state or ({}, bytes(8 * SIZE), bytes(8 * SIZE), bytes(4 * SIZE))
        self.weights, self.force, self.counts = array("f", weights), array("f", force), array("H", counts)
        self.n, self.seen, self.turn, self.scale, self.bias, self.pull = (rest.get(k, v) for k, v in (("n", 0), ("seen", 0), ("turn", 0), ("scale", 1.0), ("bias", 0.0), ("pull", .01)))
        self.measured = None

    def state(self): return {k: getattr(self, k) for k in ("n", "seen", "turn", "scale", "bias", "pull")}, self.weights.tobytes(), self.force.tobytes(), self.counts.tobytes()

    def pieces(self, t): return array("i", sorted(raw(t)) + sorted(SIZE + p for p in manner(t, self.crowd.common)))

    def learned(self, ps):
        """the learner's opinion"""
        return self.scale * sum(map(self.weights.__getitem__, ps)) / math.sqrt(max(1, len(ps))) + self.bias

    def counted(self, ps):
        """the counter's opinion: raw and manner, each the mean log ratio times the root of its size"""
        out, total, c, both = 0.0, self.seen + PRIOR, self.counts, (self.crowd.raw, self.crowd.manner)
        cut = bisect_left(ps, SIZE)
        for table, start, some in ((both[0], 0, ps[:cut]), (both[1], SIZE, ps[cut:])):
            x = 0.0
            for p in some: q = SHARE[table[p - start]]; x += LOG((c[p] + PRIOR * q) / (total * q))
            out += x / math.sqrt(max(1, len(some)))
        return out

    def step(self, ps, theirs):
        """one step towards the right answer: every place moves against its error, the less the more it has moved before"""
        chance = 1 / (1 + math.exp(-max(-30, min(30, self.learned(ps)))))
        error = (chance - theirs) * (AGAINST if theirs else 1)
        move, w, f = error / math.sqrt(max(1, len(ps))), self.weights, self.force
        square, rate, root = move * move, RATE * move / self.scale, math.sqrt
        for p in ps: f[p] += square; w[p] -= rate / root(f[p] + .01)
        self.pull += error * error; self.bias -= RATE * error / math.sqrt(self.pull)

    def add(self, t):
        """learn one message"""
        self.n += 1
        if not self.crowd or not self.others: return
        ps, c = self.pieces(t), self.counts
        if self.seen >= FULL: self.seen //= 2; self.counts = c = array("H", [x >> 1 for x in c])
        self.seen += 1
        for p in ps: c[p] = min(65535, c[p] + 1)
        self.step(ps, 1)
        for _ in range(AGAINST): self.step(self.others[self.turn % len(self.others)], 0); self.turn += 1
        self.scale *= FADE
        if self.scale < 1e-4: self.weights, self.scale = array("f", [w * self.scale for w in self.weights]), 1.0

    def measure(self):
        """what strangers sound like to both now, so that their votes can be added; measured again when a tenth more is known"""
        if not self.measured or self.n > 1.1 * self.measured[0]:
            (a, b), (c, d) = both = [spread([hear(ps) for ps in self.ruler]) for hear in (self.learned, self.counted)]
            votes = [(self.learned(ps) - a) / b + VOTE * (self.counted(ps) - c) / d for ps in self.ruler]
            _, wide = spread(votes)
            self.measured = (self.n, both, wide, sorted(x / wide for x in votes))
        return self.measured

    def score(self, ps):
        _, ((a, b), (c, d)), wide, _ = self.measure()
        return ((self.learned(ps) - a) / b + VOTE * (self.counted(ps) - c) / d) / wide

    def hears(self, t):
        """how much a text sounds like this person: 0 = like the average stranger, 1 = one deviation more, and so on"""
        return self.score(self.pieces(t)) if self.crowd and self.others else 0.0

    def beats(self, x):
        """what share of the strangers sounds less like this person than a text with the value x?"""
        s = self.measure()[3]
        return (bisect_left(s, x) + .5) / (len(s) + 1)
