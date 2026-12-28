"""One person in one language: the voice, the moves, the moments. Read from the file once, then kept up to date message by message."""
import math

from . import moves
from .moments import Moments
from .store import KEEP
from .voice import WORD, Voice

SAY = {"en": {"about": "What is known about them, counted in {n} messages and compared with {m} other people:", "line": "{x}: in {a} of 100 messages (others {b})", "nothing": "Not much is known about them yet."},
       "de": {"about": "Was über sie bekannt ist, gezählt in {n} Nachrichten und verglichen mit {m} anderen Menschen:", "line": "{x}: in {a} von 100 Nachrichten (andere {b})", "nothing": "Über sie ist noch nicht viel bekannt."}}
HABIT, ANSWER = {"en": 1, "de": 3}, {"en": 2, "de": 4}


def tells(x, text):
    """how telling a message is, short or long"""
    return x / math.sqrt(max(3, len(WORD.findall(text))))


def times(f, ui="en"):
    s = f"{f:.1f}".removesuffix(".0")
    return s.replace(".", ",") if ui == "de" else s


class Mind:
    def __init__(self, store, who, lang):
        self.store, self.who, self.lang, self.newest = store, who, lang, 0
        state, counts, self.until = store.counted(who, lang)
        self.voice, self.moves, self.said, self.told = Voice(lang, state), moves.Profile(lang, counts), [], (0, 0)
        self.moments = Moments(self.voice)
        self.catch_up(self.until)

    def catch_up(self, until=0):
        """what is in the file but not here yet; imported messages are older but have higher numbers, so the last one that was learned from (until) says which are new"""
        rows, new = [m for m in self.store.said(self.who, self.lang, limit=KEEP) if m["id"] > self.newest], []
        for m in rows:
            learn = m["id"] > until
            x = self.hear(m["id"], m["text"], m["before"] or "", m["ts"], m["voice"], learn, m["telling"])
            if learn and x is not None: new.append((x, m["id"]))
        if new: self.store.heard(new)

    def hear(self, number, text, before, ts, spoken=False, learn=True, telling=None):
        """one more message -> how much it sounded like the person before it was learned from (None: not judged). Of voice notes only the words count: their capitals
        and full stops come from the speech recogniser"""
        x = None
        if learn:
            if not spoken: x = self.voice.hears(text) if self.voice.n >= 5 else None; self.voice.add(text)
            self.moves.add(text); self.until = max(self.until, number)
        self.newest = max(self.newest, number)
        self.moments.add(text, before, number, telling if telling is not None else tells(x or 0, text))
        self.said.append((text, int(ts // 86400)))
        return x

    def refresh(self):
        """how telling is each moment, now that more is known? In quiet minutes, when a tenth more has been learned"""
        if self.voice.n <= 1.1 * self.store.get(self.who, f"told {self.lang}", 0): return
        n, values = self.voice.n, [(tells(self.voice.hears(t), t), mark) for t, _, _, mark in list(self.moments.items)]
        self.moments.telling[:len(values)] = [x for x, _ in values]; self.moments.sorted = (None, [], [])
        with self.store.db() as c: c.executemany("update said set telling=? where id=?", values)
        self.store.set(self.who, f"told {self.lang}", n)

    def rows(self, limit=3000): return self.said[-limit:]
    def save(self): self.store.keep(self.who, self.lang, self.voice, self.moves, self.until)

    def striking(self, most=6):
        """the moves that set them apart, without those the owner has struck out -> [(move, deviations, times as often as others)]"""
        out = self.store.get(self.who, "struck", [])
        return [x for x in self.moves.striking(most + len(out)) if x[0] not in out][:most]

    def known(self, ui="en", most=7):
        """how they think, in words"""
        s, more = SAY[ui], self.striking(most)
        if not more: return s["nothing"]
        def line(k, f): return "- " + s["line"].format(x=moves.MOVES[k][HABIT[ui]], a=round(100 * self.moves.rate(k)), b=round(100 * self.moves.rate(k) / f))
        return "\n".join([s["about"].format(n=len(self.said), m=self.moves.tables.about["people"])] + [line(k, f) for k, _, f in more + self.moves.missing()])
