"""Builds crowd/<language>.bin: how often everybody else uses every piece of language. Only sums go in, and only pieces that at least three people used.
The crowd should come from more than one kind of chat, otherwise everybody who writes elsewhere sounds special.
usage: python3 tools/crowd.py en "where the messages come from" < messages.jsonl      (one {"who": ..., "text": ..., "kind": ...} per line, at most a few per person)"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import voice

lang, source = sys.argv[1:3]
rows = [json.loads(x) for x in sys.stdin]
kinds, words, size = {r["kind"] for r in rows}, {}, Counter(r["kind"] for r in rows)
for r in rows:
    for w in {w.lower() for w in voice.WORD.findall(r["text"])}: words.setdefault(w, Counter())[r["kind"]] += 1
common = sorted(words, key=lambda w: -min(words[w][k] / size[k] for k in kinds))[:500]        # common in every kind of chat, so no word of a subject
tables = b""
for pieces in (voice.raw, lambda t: voice.manner(t, frozenset(common))):
    count, people = [0] * voice.SIZE, [set() for _ in range(voice.SIZE)]
    for r in rows:
        for p in pieces(r["text"]):
            count[p] += 1
            if len(people[p]) < 3: people[p].add(r["who"])
    share = [((c + .5) if len(s) >= 3 else .5) / (len(rows) + 1) for c, s in zip(count, people)]
    tables += bytes(min(255, round(-math.log(x) * voice.STEP)) for x in share)
about = {"language": lang, "messages": len(rows), "people": len({r["who"] for r in rows}), "source": source, "common": common}
Path(voice.__file__).with_name("crowd").joinpath(f"{lang}.bin").write_bytes(json.dumps(about, ensure_ascii=False).encode() + b"\n" + tables)
print(lang, about["messages"], "messages,", about["people"], "people")
