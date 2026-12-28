"""Builds crowd/<language>.people: messages of strangers the voice learns against, only as places in a table (hashes), no text.
usage: python3 tools/people.py en < messages.jsonl      (one {"who": ..., "text": ..., "kind": ...} per line). Takes one message per person and equally many of every kind of chat; none with a long number, an address, a link or a password in it."""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import voice

lang, many, rows, kinds = sys.argv[1], int((sys.argv[2:] or ["1300"])[0]), [json.loads(x) for x in sys.stdin], {}
PRIVATE = re.compile(r"\d{4,}|@|https?:|www\.|passw|\bpw\b|\bpin\b|kennwort|iban|konto|login|token|```", re.I)
random.Random(1).shuffle(rows)
for r in rows:
    if not PRIVATE.search(r["text"]): kinds.setdefault(r["kind"], {}).setdefault(r["who"], r["text"])
texts = [t for of in kinds.values() for t in list(of.values())[:many // len(kinds)]]
random.Random(2).shuffle(texts)
common = voice.Crowd(lang).common
data = voice.pack([sorted(voice.raw(t)) + sorted(voice.SIZE + p for p in voice.manner(t, common)) for t in texts])
Path(voice.__file__).with_name("crowd").joinpath(f"{lang}.people").write_bytes(data)
print(lang, len(texts), "strangers,", len(data) // 1024, "KB")
if len(sys.argv) > 3: Path(sys.argv[3]).write_text(json.dumps(texts, ensure_ascii=False))        # to leave them out of a test
