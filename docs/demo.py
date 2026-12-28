"""The demo from the README, with your own model: made-up people are learned for real, then everybody's twin answers the same questions from the same
facts. Writes docs/demo.json; docs/images.py draws the pictures from it. Nothing is picked by hand: the file holds every answer of the last run.

    python3 docs/demo.py --url http://127.0.0.1:8000/v1 --model my-model            any OpenAI-compatible server, about a minute per person
    python3 docs/demo.py --model my-model --only Kim                                learn one person again, keep the others
"""
import argparse
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tests")]
import load  # noqa: E402,F401
import people  # noqa: E402
from carbon_twin import engine, look, moves, own, store  # noqa: E402
from demo_people import PEOPLE  # noqa: E402

PEOPLE["Jo"] = people.JO
# question, facts, and what every answer has to contain (figures may be written out)
QUESTIONS = {
"en": [("Do I need an umbrella today?", "forecast for today: dry until 2 pm, then rain (90 %), 14 °C, wind 35 km/h", [r"\b2|two", r"90|ninety", r"rain|wet"]),
       ("Did my backup work?", "backup: last run 03:12, ok, 48.2 GB; photos folder skipped (disk not mounted); next run tonight at 03:00", [r"48\.2", r"photo", r"disk|mount"]),
       ("When does my train leave?", "train 723, platform 7, planned 16:48, 12 minutes late", [r"17:00|5 ?pm|5:00|five", r"\b7\b|seven"]),
       ("Can I freeze cooked rice?", "cooked rice: cool it within an hour, freeze it for up to 3 months, reheat it until it is steaming hot", [r"hour", r"3|three", r"steam|hot"])],
"de": [("Brauch ich heute einen Regenschirm?", "Vorhersage für heute: trocken bis 14 Uhr, danach Regen (90 %), 14 °C, Wind 35 km/h", [r"\b14|zwei", r"90|neunzig", r"regen|regnet|nass"]),
       ("Hat das Backup geklappt?", "Backup: letzter Lauf 03:12, ok, 48,2 GB; Ordner Fotos übersprungen (Platte nicht eingehängt); nächster Lauf heute Nacht um 03:00", [r"48[.,]2", r"foto", r"platte|eingeh"])],
"es": [("¿Necesito paraguas hoy?", "pronóstico para hoy: seco hasta las 14, después lluvia (90 %), 14 °C, viento de 35 km/h", [r"\b14|dos", r"90|noventa", r"lluvia|llueve|llover"]),
       ("¿Anduvo la copia de seguridad?", "copia de seguridad: última a las 03:12, ok, 48,2 GB; carpeta Fotos omitida (disco no montado); próxima esta noche a las 03:00", [r"48[.,]2", r"foto", r"disco|montad"])]}
WOULD = {"en": "Should I buy a used e-bike?", "de": "Soll ich mir ein gebrauchtes E-Bike kaufen?", "es": "¿Me compro una bici eléctrica usada?"}          # for /twin ask: what would this person say?
SYSTEM = "You are the personal assistant of the person who writes to you in a chat. Answer briefly, completely and correctly, in the language of the question."


def main():
    a = argparse.ArgumentParser(); a.add_argument("--url", default="http://127.0.0.1:8000/v1"); a.add_argument("--model", required=True); a.add_argument("--key", default="none")
    a.add_argument("--learn", default="{}", help='extra fields for the learning calls, e.g. {"reasoning_effort": "none"}')
    a.add_argument("--chat", default="{}", help='extra fields for the answers, e.g. {"reasoning_effort": "low"}')
    a.add_argument("--only", default="", help="names, comma-separated"); a.add_argument("--out", default=str(HERE / "demo.json"))
    o = a.parse_args(); file = Path(o.out)

    def call(messages, **more):
        body = {"model": o.model, "messages": messages, "temperature": .3, **more}
        r = urllib.request.Request(o.url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {o.key}"})
        return json.load(urllib.request.urlopen(r, timeout=300))["choices"][0]["message"]["content"] or ""

    def ask(instructions, text, schema, max_tokens, temperature=.3):
        t = call([{"role": "system", "content": instructions}, {"role": "user", "content": text}], max_tokens=max_tokens, temperature=temperature,
                 response_format={"type": "json_schema", "json_schema": {"name": "carbon_twin", "schema": schema}}, **json.loads(o.learn))
        m = re.search(r"\{.*\}", t, re.S)
        try: return json.loads(m[0]) if m else None
        except ValueError: return None

    def answer(q, facts, card=""): return call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"{q}\n\n[What you know about this: {facts}]" + card}], max_tokens=2500, **json.loads(o.chat)).strip()

    out = json.loads(file.read_text()) if o.only and file.exists() else {"model": o.model, "without": {lang: [answer(q, f) for q, f, _ in some] for lang, some in QUESTIONS.items()}, "people": {}}
    out["questions"] = {lang: [[q, f] for q, f, _ in some] for lang, some in QUESTIONS.items()}
    for name in [n.strip() for n in o.only.split(",") if n.strip()] or PEOPLE:
        twin, who, lang = engine.Twin(tempfile.mkdtemp(), ask, "en"), store.person("demo", name), ""
        for i, (before, text) in enumerate(PEOPLE[name]):          # eight messages a day, one week
            lang = own.language(text, lang); twin.store.add(who, text, lang, False, before, 1.75e9 + i * 3 * 3600)
        twin.store.set(who, "lang", lang)
        learner, answers, before_pen, lost = twin.learner(who, True), [], [], []
        got = learner.round(who); twin.remember(who); twin.practise(who); writer = twin.pen(who, lang)
        p, mind = twin.profile(who, lang), twin.mind(who, lang)
        for i, (q, facts, must) in enumerate(QUESTIONS[lang]):
            now, draw = p.now(f"{name}{i}", bool(writer))
            plain = answer(q, facts, f"\n\n{p.text(bool(writer))}\n{p.fitting(q, pen=bool(writer))[0]}\n{now}")
            new = writer.reply(plain, lambda t: look.finish(t, draw, lang, p.own)) if writer else None                                                    # one line per message
            before_pen.append(plain); answers.append("\n".join(new) if new else look.finish(plain, draw, lang, p.own)); lost += [x for x in must if not re.search(x, answers[-1], re.I)]
        said, proof = learner.speak(who, lang, WOULD[lang]) or ("", [])
        out["people"][name] = {"language": lang, "messages": len(PEOPLE[name]), "likeness": got["likeness"], "ear": twin.ear(who, lang), "look": p.habits(), "words": [x for x, *_ in p.favourites], "leaves out": p.without,
                               "reactions": p.reactions, "ways": [[moves.MOVES[k][1], round(f, 1)] for k, _, f in mind.striking()], "rarely": [[moves.MOVES[k][1], round(f, 1)] for k, _, f in mind.moves.missing()],
                               "answers": answers, "before the pen": before_pen, "pairs": twin.store.paired(who, lang), "facts lost": lost, "would": [WOULD[lang], said, [t for t, _ in proof]], "ideas": learner.imagine(who, lang, 3), "/twin": twin.status(who), "/twin card": p.text(bool(writer)), "moments": p.fitting(QUESTIONS[lang][1][0])[0]}
        file.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
        d = out["people"][name]
        print(f"== {name} ({lang}): ways {d['ways']}, words {d['words']}, facts lost {lost}", f"{WOULD[lang]}  ->  {said!r}", f"ideas {d['ideas']}", *(f"{q}  ->  {t!r}" for (q, *_), t in zip(QUESTIONS[lang], answers)), sep="\n   ", flush=True)
    print("== without:", *(f"\n   {t!r}" for some in out["without"].values() for t in some))


if __name__ == "__main__": main()
