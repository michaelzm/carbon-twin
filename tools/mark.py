"""Has a language model mark messages with the moves of moves.py, for tools/moves.py. Any server that speaks the OpenAI protocol will do; about 12 messages a second on one graphics card.
usage: python3 tools/mark.py people.jsonl marked.jsonl [http://127.0.0.1:8000/v1] [model]
  people.jsonl   {"who": ..., "place": ..., "text": ..., "before": ...} per line; before = what was said to them, may be missing. Goes on where it stopped."""
import importlib
import json
import random
import sys
import types
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if "carbon_twin" not in sys.modules: sys.modules["carbon_twin"] = types.ModuleType("carbon_twin"); sys.modules["carbon_twin"].__path__ = [str(ROOT)]
moves = importlib.import_module("carbon_twin.moves")
TASK = ("Below are numbered chat messages by different people. In brackets: what was said just before. For each message list the numbers of ALL moves it clearly contains "
        "(usually 1 to 4, sometimes none). Mark only what the message itself does, not the text in brackets.\n\nMoves:\n" + "\n".join(f"{i}. {m[0]}" for i, m in enumerate(moves.MOVES.values(), 1))
        + '\n\nJSON: {"moves": [[1, 12], [], ...]} with exactly %d lists in the same order.')


def ask(url, model, rows):
    n, text = len(rows), "\n".join(f"{i}. " + (f"[… {' '.join(r['before'].split())[-120:]}] " if r.get("before") else "") + " / ".join(r["text"].split("\n"))[:300] for i, r in enumerate(rows, 1))
    form = {"type": "object", "properties": {"moves": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "minItems": n, "maxItems": n}}, "required": ["moves"], "additionalProperties": False}
    body = {"model": model, "messages": [{"role": "system", "content": TASK % n}, {"role": "user", "content": text}], "temperature": 0, "max_tokens": 40 * n, "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "moves", "schema": form, "strict": True}}}
    request = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"content-type": "application/json"})
    return json.loads(json.load(urllib.request.urlopen(request, timeout=180))["choices"][0]["message"]["content"])["moves"]


if __name__ == "__main__":
    source, target, url, model = (sys.argv[1:] + ["http://127.0.0.1:8000/v1", "default"][len(sys.argv) - 3:])[:4]
    done = {(r["who"], r["text"]) for r in map(json.loads, open(target))} if Path(target).exists() else set()
    rows = [r for r in map(json.loads, open(source)) if (r["who"], r["text"]) not in done]
    random.Random(1).shuffle(rows)
    with open(target, "a") as out:
        for a in range(0, len(rows), 12):
            part = rows[a:a + 12]
            try: got = ask(url, model, part)
            except (ValueError, KeyError, OSError) as e: print("skipped:", e); continue
            for r, m in zip(part, got): out.write(json.dumps({**r, "moves": [moves.KEYS[i - 1] for i in m if 1 <= i <= len(moves.KEYS)]}, ensure_ascii=False) + "\n")
            print(a + len(part), "of", len(rows), end="\r", flush=True)
