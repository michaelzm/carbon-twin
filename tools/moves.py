"""Builds crowd/<language>.moves from messages that a language model has marked with the moves of moves.py, and from many people's messages for the norm.
Needs numpy, scipy and scikit-learn (the plugin itself needs nothing). Only weights and averages go into the file, no text.
usage: python3 tools/moves.py en marked.jsonl people.jsonl
  marked.jsonl   {"who": ..., "place": ..., "text": ..., "moves": ["why", "doubt"]} per line; place = the kind of chat     (tools/mark.py makes it)
  people.jsonl   {"who": ..., "place": ..., "text": ...} per line, at least 15 messages per person"""
import importlib
import json
import sys
import types
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
if "carbon_twin" not in sys.modules: sys.modules["carbon_twin"] = types.ModuleType("carbon_twin"); sys.modules["carbon_twin"].__path__ = [str(ROOT)]
moves, voice = importlib.import_module("carbon_twin.moves"), importlib.import_module("carbon_twin.voice")


def table(texts):
    rows = [sorted({p & (moves.PLACES - 1) for p in voice.raw(t)}) for t in texts]
    ends = np.cumsum([0] + [len(r) for r in rows])
    return sp.csr_matrix((np.concatenate([np.full(len(r), 1 / max(1, len(r)) ** .5, np.float32) for r in rows]), np.concatenate([np.array(r, np.int64) for r in rows]), ends), (len(rows), moves.PLACES))


def valid(z, y, who, fold, place, strength):
    """does it hold for people it has never seen? Tables learned without a person against the model's own marks of that person: correlation of the rates over people,
    who are only compared with people from the same place (chats of one kind)"""
    p = np.zeros(len(y))
    for f in range(4):
        out = fold == f
        if y[~out].sum() < 8: return 0
        p[out] = LogisticRegression(alpha=1 / strength, max_iter=400).fit(z[~out], y[~out]).predict_proba(z[out])[:, 1]
    n = np.bincount(who)
    some = n >= 40                                      # people with enough marked messages
    a, b = (np.bincount(who, v)[some] / n[some] for v in (p, y.astype(float)))
    at = np.zeros(len(n), int); at[who] = place; at = at[some]
    for x in set(at): a[at == x] -= a[at == x].mean(); b[at == x] -= b[at == x].mean()
    return float(np.corrcoef(a, b)[0, 1]) if some.sum() >= 8 and b.std() > 0 else 0


def build(lang, marked, people, strength=20.0, least=.4):
    z, keys, body, scale, bias, trust = table([r["text"] for r in marked]), [], b"", [], [], []
    who = np.unique([r["who"] for r in marked], return_inverse=True)[1]
    place = np.unique([r.get("place", "") for r in marked], return_inverse=True)[1]
    fold = np.random.default_rng(1).integers(0, 4, who.max() + 1)[who]
    for k in moves.KEYS:
        y = np.array([k in r["moves"] for r in marked])
        if y.sum() < 40: continue                       # too rare to be learned
        r = valid(z, y, who, fold, place, strength)
        print(f"  {k:10} in {y.mean():.1%} of messages, holds for new people r = {r:+.2f}" + ("" if r >= least else "   left out"))
        if r < least: continue
        trust.append(round(r, 2))
        m = LogisticRegression(alpha=1 / strength, max_iter=400).fit(z, y)
        w = m.coef_[0]; s = np.abs(w).max() / 127
        keys.append(k); scale.append(float(s)); bias.append(float(m.intercept_[0])); body += np.round(w / s).astype(np.int8).tobytes()
    who = defaultdict(list)
    for r in people: who[r.get("place", ""), r["who"]].append(r["text"])
    who = {k: v for k, v in who.items() if len(v) >= 15}
    place, who = np.array([k[0] for k in who]), list(who.values())
    owner = np.repeat(np.arange(len(who)), [len(v) for v in who])
    x = table([t for v in who for t in v])
    weights = np.frombuffer(body, np.int8).reshape(len(keys), -1).astype(float) * np.array(scale)[:, None]
    p = 1 / (1 + np.exp(-(x @ weights.T + np.array(bias))))
    n = np.bincount(owner).astype(float)
    mean = np.stack([np.bincount(owner, p[:, i]) / n for i in range(len(keys))], 1)
    within = np.array([(np.bincount(owner, (p[:, i] - mean[owner, i]) ** 2) / np.maximum(1, n - 1)).mean() for i in range(len(keys))])
    kinds = [mean[place == k] for k in sorted(set(place))]                    # every kind of chat counts the same, and people are compared within their own
    usual, between = np.mean([k.mean(0) for k in kinds], 0), np.maximum(np.mean([k.var(0) for k in kinds], 0) - within * (1 / n).mean(), 1e-7)
    about = {"language": lang, "marked": len(marked), "people": len(who), "moves": keys, "trust": trust, "scale": scale, "bias": bias, "usual": usual.round(5).tolist(), "spread": np.sqrt(between).round(5).tolist(), "prior": np.minimum(2000, within / between).round(1).tolist()}
    return json.dumps(about).encode() + b"\n" + body, about


if __name__ == "__main__":
    lang = sys.argv[1]
    marked, people = ([json.loads(x) for x in open(f)] for f in sys.argv[2:4])
    data, about = build(lang, marked, people)
    (ROOT / "crowd" / f"{lang}.moves").write_bytes(data)
    print(lang, len(marked), "marked messages,", about["people"], "people for the norm,", len(about["moves"]), "moves")
