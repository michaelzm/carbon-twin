"""Builds crowd/<language>.words: which words are ordinary, which are names? The fact check needs that to notice a name the model has made up.
The file holds only fingerprints, and only of words that at least three people used.
usage: python3 tools/words.py de names.txt < messages.jsonl      (one {"who": ..., "text": ...} per line; names.txt: known first names in small letters, separated by spaces or lines)"""
import json
import re
import sys
import zlib
from array import array
from collections import Counter
from pathlib import Path

lang, first = sys.argv[1], set(Path(sys.argv[2]).read_text().split())
ARTICLES = set({"de": """der die das den dem des ein eine einen einem einer eines kein keine keinen keinem keiner mein meine meinen meinem meiner dein deine deinen deinem sein seine seinen seinem seiner ihr
ihre ihren ihrem ihrer unser unsere unseren eure euer dieser diese dieses diesen diesem jeder jede jedes jeden jedem alle beide viele viel mehr wenig kaum welche welcher welches zwei drei im am zum zur beim vom ins ans""",
    "en": "the a an this that these those my your his her its our their some any no every each all many much more few two three"}.get(lang, "").split())       # what follows one of these is a thing
THINGS = set("""hause minuten stunden sekunden tagen wochen monaten jahren gramm kilo liter grad euro cent prozent uhr montag dienstag mittwoch donnerstag freitag samstag sonntag weihnachten ostern
silvester monday tuesday wednesday thursday friday saturday sunday christmas easter""".split())      # always with a capital and still no names
people, seen, high, low, after = Counter(), set(), Counter(), Counter(), Counter()
for line in sys.stdin:
    who, t = (x := json.loads(line))["who"], x["text"]
    found = list(re.finditer(r"[^\W\d_]{2,}", t))
    seen.update((who, m[0].lower()) for m in found)
    for i, m in enumerate(found):
        before, w = t[:m.start()].rstrip(), m[0].lower()
        if not before or before[-1] in ".!?:\n–-•\"“„(…*" or m[0].isupper(): continue                 # a capital at the start of a sentence, or ALL CAPS, says nothing
        if m[0][0].isupper(): high[w] += 1; after[w] += before[-1].isdigit() or i > 0 and found[i - 1][0].lower() in ARTICLES
        else: low[w] += 1
for _, w in seen: people[w] += 1


def name(w):
    n, h = high[w] + low[w], high[w]
    if w in THINGS: return False
    if lang == "de" and people[w] < 12: return w in first and h > 0 and not low[w]                   # every German noun has a capital, so a rare one is no name for that
    if w in first and people[w] < 40 and h >= 3 and h >= .9 * n and after[w] <= .5 * h: return True
    return after[w] <= .1 * h and (n >= 8 and h >= (.9 if lang == "de" else .8) * n or people[w] < 12 and h >= 2 and h >= .9 * n)


table = {zlib.crc32(w.encode()) & 0xFFFFFFFC: (n >= 12) + 2 * name(w) for w, n in people.items() if n >= 3}
array("I", sorted(h | f for h, f in table.items())).tofile(open(Path(__file__).parent.parent / "crowd" / f"{lang}.words", "wb"))
print(lang, len(table), "words,", sum(f & 1 for f in table.values()), "common,", sum(f >> 1 for f in table.values()), "names")
