"""The EAR: a small classifier that learns to tell the person from the average. It is trained on pairs that say the same thing, so it hears style, not topics.
Likeness of a text: 0 = sounds like the average, 1 = sounds like the person's own new messages, above 1 = a parody of them."""
import math

from . import look, wording

SIZES = (4, 8, 14, 25)


def signs(t, lang="", spoken=False):
    """what the ear listens to in one message: look, length, wording. The look of a voice note is the speech recogniser's and does not count."""
    m = look.measure(t, lang)
    out = {} if spoken else {k: bool(v) for k, v in m.items() if k not in ("words", "per_sentence")}
    if m: out.update({f"longer than {s}": m["words"] > s for s in SIZES})
    return out, {g for g in wording.grams(t) if g.count(" ") < 2}


class Ear:
    def __init__(self, pairs, lang=""):
        """pairs: (what the person wrote, the same from an average person, was it a voice note?)"""
        self.lang, both = lang, {}
        self.yes, self.seen, self.word = ({}, {}), ({}, {}), ({}, {})
        for *pair, spoken in pairs:
            for side, t in enumerate(pair):
                s, w = signs(t, lang, spoken)
                for k, v in s.items():
                    self.seen[side][k] = self.seen[side].get(k, 0) + 1
                    self.yes[side][k] = self.yes[side].get(k, 0) + v
                for g in w:
                    self.word[side][g] = self.word[side].get(g, 0) + 1
                    both[g] = both.get(g, 0) + 1
        self.words = {g for g, c in both.items() if c >= 4}

    def hear(self, t, spoken=False):
        """> 0: more like the person, < 0: more like the average"""
        s, w = signs(t, self.lang, spoken)
        def p(side, k): return (self.yes[side].get(k, 0) + .7) / (self.seen[side].get(k, 0) + 1.4)
        total = sum(math.log(p(0, k) / p(1, k)) if v else math.log((1 - p(0, k)) / (1 - p(1, k))) for k, v in s.items())
        clip = lambda x: max(-1.5, min(1.5, x))
        return total + sum(clip(math.log((self.word[0].get(g, 0) + .7) / (self.word[1].get(g, 0) + .7))) for g in w & self.words)

    def likeness(self, twin, average, real, spoken=()):
        """three lists of texts with the same content -> likeness of the twin, or None if this person can't be told from the average"""
        spoken = list(spoken) or [False] * len(real)
        mean = lambda texts: sum(max(-8, min(8, self.hear(t, v))) for t, v in zip(texts, spoken)) / max(1, len(texts))
        low, high = mean(average), mean(real)
        return (mean(twin) - low) / (high - low) if high - low > 1 else None
