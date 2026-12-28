"""MOMENTS: everything the person has said together with what was said to them just before, and an index of its words, like the one at the back of a book.
For a new situation it gives back the moments that resemble it most and tell most about the person. A lookup: no model, no vectors, about 30
milliseconds with twenty thousand messages. (Compared with a multilingual embedding on 2 x 2 sets of strangers it finds equally good moments.)"""
import math
import re

from .voice import SHARE, WORD, place, spread

SAME = .5                                # a past moment that has half of what the situation is about is about the same thing
STEM = 7                                 # "Rechnungen" and "Rechnung" meet at their first letters
SECRET = re.compile(r"passwor|passwd|\bpw\b|\bpin\b|\bpuk\b|\btan\b|\bcode\b|token|\bkey\b|iban|login|kennwort|konto|contrase|clave|mot de passe|senha|wachtwoord|has[lł]|şifre|lösenord|kata sandi|парол|\d{4,}|@|https?:|www\.|```", re.I)


class Moments:
    def __init__(self, voice):
        self.voice, self.items, self.at, self.rare, self.telling, self.sorted = voice, [], ({}, {}), {}, [], (None, [], [])

    def rarity(self, w):
        """how special is a word? Looked up in the table of the crowd"""
        if w not in self.rare:
            crowd = self.voice.crowd
            self.rare[w] = -math.log(max(SHARE[crowd.raw[place("w" + x)]] for x in (w, w.lower()))) if crowd else 5.0
        return self.rare[w]

    def terms(self, t):
        out = {}
        for w in WORD.findall(t):
            if len(w) > 2 and (r := self.rarity(w)) > 3.2: out[w.lower()[:STEM]] = max(r, out.get(w.lower()[:STEM], 0))
        size = math.sqrt(sum(x * x for x in out.values())) or 1
        return {k: x / size for k, x in out.items()}

    def add(self, text, before="", mark=None, telling=0.0):
        """mark: whatever the caller wants back · telling: how much it sounds like this person and nobody else"""
        n = len(self.items)
        self.telling.append(telling)
        self.items.append((text, before, len(WORD.findall(text)), mark))
        for side, t in enumerate((before[-300:], text)):
            for k, x in self.terms(t).items(): self.at[side].setdefault(k, []).append((n, x))

    def alike(self, situation):
        """({number: 0..1} how much a past moment, or what the person said in it, resembles the situation,
        {number: 0..1} how much of what the situation is about turns up there)"""
        out, share, asked = {}, {}, self.terms(situation[-600:])
        for side in (0, 1):
            got, met = {}, {}
            for k, x in asked.items():
                for n, y in self.at[side].get(k, ()): got[n] = got.get(n, 0) + x * y; met[n] = met.get(n, 0) + x * x
            for n, s in got.items(): out[n], share[n] = max(s, out.get(n, 0)), max(met[n], share.get(n, 0))
        return out, share

    def ready(self, least, most):
        """all moments that may be shown, short ones first, and how telling each one is; prepared once and used until there is a new moment"""
        told, key = self.telling, (len(self.items), least, most)
        if self.sorted[0] != key:
            pool = sorted((n for n, (t, _, size, _) in enumerate(self.items) if least <= size <= most and not SECRET.search(t)), key=lambda n: (self.items[n][2], n))
            c, d = spread([told[n] for n in pool])
            self.sorted = (key, pool, [max(-2, min(2, (told[n] - c) / d)) for n in pool])
        return self.sorted[1:]

    def find(self, situation, count=12, telling=1.0, least=3, most=60, fits=lambda text: True):
        """`count` moments -> [(text, before, words, mark)], the best last. First what is clearly about the same thing, however short the reaction was. The rest with
        lengths spread like the person's own: of every length the one that is most alike and most telling"""
        near, share = self.alike(situation)
        pool, told = self.ready(least, most)
        out = [n for n in sorted((n for n, x in share.items() if x >= SAME), key=lambda n: (-share[n], -near[n]))[:20] if self.items[n][2] <= most and not SECRET.search(self.items[n][0]) and fits(self.items[n][0])][:count // 4]
        if not pool: return [self.items[n] for n in out]
        a, b = spread([near.get(n, 0) for n in pool])
        value = {n: min(4, (near.get(n, 0) - a) / b) + telling * x for n, x in zip(pool, told)}
        words, left = [{x.lower() for x in WORD.findall(self.items[n][0])} for n in out], count - len(out)
        for k in range(left):
            for n in sorted(pool[k * len(pool) // left:(k + 1) * len(pool) // left], key=value.get, reverse=True):
                if n in out or not fits(self.items[n][0]): continue
                w = {x.lower() for x in WORD.findall(self.items[n][0])}
                if all(len(w & o) <= .6 * len(w) for o in words): out.append(n); words.append(w); break
        return [self.items[n] for n in sorted(out, key=lambda n: value.get(n, 9))]
