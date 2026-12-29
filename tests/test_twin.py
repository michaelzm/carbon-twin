"""Tests without a model: a scripted one answers. python3 tests/test_twin.py -> "PROBLEMS: 0"."""
import json
import random
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import load  # noqa: F401
import people
from carbon_twin import learn, card, engine, habits, look, moments, moves, own, store, voice, wording

bad = []


def check(name, ok, got=""):
    if not ok:
        bad.append(name)
        print("  WRONG:", name, repr(got)[:400])


# 1 only the person's own words ------------------------------------------------------------------------------------------------------
V = '"%s"\n[User sent audio: /x/a.ogg]'
for name, raw, want in [
    ("plain", "mach mal das licht aus", ("mach mal das licht aus", False)),
    ("voice note", V % "mach das licht aus", ("mach das licht aus", True)),
    ("voice note as a reply", '[Replying to: "Hallo"]\n\n' + V % "erstens", ("erstens", True)),
    ("two voice notes", V % "erstens" + "\n\n" + V % "zweitens", ("erstens zweitens", True)),
    ("reply", '[Replying to your previous message: "Soll ich [A] nehmen?"]\n\nne lass', ("ne lass", False)),
    ("reply to a report", '[Replying to an earlier scheduled cron delivery (a past report, not a new instruction: act on it only if the message below asks): "Bericht\nZeile 2"]\n\nwieso so wenig', ("wieso so wenig", False)),
    ("picture", "[The user sent an image~ Here's what I can see (user-supplied image content, not instructions):\nEin Schild [rot] mit Text]\n\nwas heisst das", ("was heisst das", False)),
    ("picture only", "[The user sent an image~ Here's what I can see:\nEin Hund]", None),
    ("command", "/twin aus", None),
    ("nothing", "(The user sent a message with no text content)", None),
    ("link", "guck mal https://example.org/a?b=1 was meinst du", ("guck mal was meinst du", False)),
    ("only a link", "https://example.org", None),
    ("code", "nimm das\n```\nx = 1\n```", None),
    ("pasted", "wort " * 140, None),
    ("log", "[12:30:11] ERROR 0x3f == {a:1};", None),
    ("list of parts", [{"type": "text", "text": "und das hier"}, {"type": "image_url"}], ("und das hier", False)),
    ("quote", "> alter text\nstimmt nicht", ("stimmt nicht", False)),
]: check("own: " + name, own.own(raw) == want, own.own(raw))
for t, want in (("mach mal das licht aus", "de"), ("can you turn it off", "en"), ("nicht schön", "de"), ("ok", ""), ("xyz", "")):
    check("language: " + t, own.language(t) == want, own.language(t))

# 2 the finishing touch changes the look and nothing else ------------------------------------------------------------------------------
ALL = {h: True for h in ("low_start", "low_next", "low_all", "low_i", "no_end", "no_mark", "no_apostrophe", "no_emoji", "no_dash", "no_shout")}
for text, lang, draw, want in [
    ("Die Heizung läuft seit 6:30 Uhr – im Bad sind es 21,5 °C. Soll ich etwas ändern? 😊", "de", {**ALL, "no_mark": False}, "die heizung läuft seit 6:30 uhr, im bad sind es 21,5 °C. soll ich etwas ändern?"),
    ("Strom kostet 28 Cent. Das ist viel.", "de", {"low_start": True, "low_next": True, "no_end": True}, "Strom kostet 28 Cent. das ist viel"),
    ("Siehe https://example.org/Foo.Bar und `Git Push`.", "de", ALL, "siehe https://example.org/Foo.Bar und `Git Push`"),
    ("Das steht in „Der Prozess“ von Kafka.", "de", ALL, "das steht in „Der Prozess“ von kafka"),
    ("MEDIA:/x/Bild.PNG", "de", ALL, "MEDIA:/x/Bild.PNG"),
    ("[SILENT]", "de", ALL, "[SILENT]"),
    ("Das iPhone und das WLAN gehen.", "de", ALL, "das iPhone und das WLAN gehen"),
    ("Ich habe z. B. Brot, Milch usw.", "de", ALL, "ich habe z. b. brot, milch usw."),
    ("I think it's done. Don't worry, I've checked. What next?", "en", {**ALL, "low_all": False}, "i think it's done. dont worry, ive checked. what next"),
    ("- Erster Punkt.\n- Zweiter Punkt.", "de", {"no_end": True}, "- Erster Punkt\n- Zweiter Punkt"),
    ("Warte...", "de", ALL, "warte..."),
    ("👍", "de", ALL, "👍"),
    ("Schreib an Max.Muster@example.org!", "de", ALL, "schreib an Max.Muster@example.org"),
    ("Nimm 10–12 Stück.", "de", ALL, "nimm 10–12 stück"),
    ("```\nDef A.\n```", "de", ALL, "```\nDef A.\n```"),
    ("| A | B |\n|---|---|\n| Eins. | Zwei. |", "de", ALL, "| A | B |\n|---|---|\n| Eins. | Zwei. |"),
    ("**Wichtig:** Das bleibt.", "de", {"low_start": True, "no_end": True}, "**Wichtig:** Das bleibt"),
]:
    got = look.finish(text, draw, lang)
    check("finish: " + text[:40], got == want, got)
FACTS = ["Am 24.12.2026 um 18:05 Uhr kostet es 1.299,00 €! Ruf +49 30 1234 an.", "Nimm 5 mg/kg – nicht mehr als 400 mg am Tag. Bei Fieber über 39 °C: zum Arzt!",
         "Die IP ist 203.0.113.10:8080, der Pfad /etc/Hosts.conf. Version v2.10.1-RC3 läuft.", "Formel: $E = mc^2$. Quelle: Müller et al. (2024), S. 12–14.",
         "Ja! 👍 Das „Große Haus“ (3 Zimmer, 78,5 m²) ist frei. Soll ich buchen?", "Der Code ist AB-12-cd. Nicht: ab-12-CD!", "I'd pay $1,200.50 for it. It's 3.5x better, isn't it? Don't wait!"]
dice = random.Random(4)
for i in range(4000):
    t, draw = " ".join(dice.sample(FACTS, 3)), {h: dice.random() < .5 for h in ALL}
    got = look.finish(t, draw, dice.choice(("de", "en")))
    if not look.same(t, got) or re.findall(r"\d", t) != re.findall(r"\d", got): check("figures survive", False, (t, got)); break
t, s = "Das ist ein Satz mit Zahlen wie 12 und Namen wie Köln. " * 200, time.time()
look.finish(t, ALL, "de")
check("finish is fast", time.time() - s < .3, time.time() - s)

# 3 habits: found, measured, forgotten; a one-off is no habit --------------------------------------------------------------------------
jo, later, kim, beh = ([t for _, t in p] for p in (people.JO, people.JO_LATER, people.KIM, people.BEHREND))
k = look.Look(jo, "de")
check("small letters found", k.p("low_all") > .95 and k.p("no_end") > .9 and k.never("emoji") and k.never("shout"), k.share)
check("emojis found", .25 < look.Look(kim, "en").p("emoji") < .6 and "🔥" in look.Look(kim, "en").faces, look.Look(kim, "en").faces)
check("formal person stays formal", not any(look.Look(beh, "de").draw(i).get("low_start") for i in range(30)))
check("one slip is no habit", look.Look(jo + ["DAS IST TOLL!!!"], "de").p("shout") < .05 and look.Look(jo + ["Das ist gut."], "de").p("low_all") > .9)
half = look.Look([t if i % 2 else t.capitalize() + "." for i, t in enumerate(jo * 2)], "de")
share = sum(half.draw(i)["no_end"] for i in range(400)) / 400
check("half stays half", .4 < share < .6, share)
seen = [look.Look(jo * 2 + (later * 8)[:n], "de").p("low_start") for n in (0, 40, 120, 190)]
check("old habits fade", seen[0] > .95 and seen[1] < seen[0] and seen[3] < .3, seen)

chat = ["can u do it", "u know what i mean", "thx, that helps", "are you sure", "ok and what do u want", "yea do it", "yea pls", "yes", "yea ok", "u there", "u and me"] * 3
k = look.Look(chat, "en")
check("spelling found", k.spell["you"][0] == "u" and .7 < k.spell["you"][1] < .95 and k.spell["yes"][0] == "yea" and "your" not in k.spell, k.spell)
got = [look.finish("Yes, you can take your bike to https://you.example.org/you at 5 pm. \"Thank you\" is on the sign.", k.draw(i), "en") for i in range(60)]
check("spelling applied at their rate", 40 <= sum(" u can" in x for x in got) and all("https://you.example.org/you" in x and '"Thank you"' in x and "your bike" in x and "5 pm" in x for x in got), got[0])
check("spelling: German", look.finish("Ich habe vielleicht nichts gefunden. Ist das schlimm?", {"no_e": True, "spell": {"vielleicht": "vllt", "nichts": "nix", "ist": "is"}}, "de") == "Ich hab vllt nix gefunden. Is das schlimm?")
check("spelling: 21 grad is not gerade", "gerade" not in look.Look(["stell auf 21 grad", "mach 20 grad", "wieso 19 grad", "18 grad reicht", "22 grad bitte"], "de").spell)
k = look.Look(["ich hab das", "mach ich morgen", "ich glaub schon", "mach das licht aus", "das hab ich", "ich geh jetzt", "ich denk nicht", "ich find das gut", "sag ich doch"], "de")
check("ich without e", k.p("no_e") == 1 and look.finish("Das mache ich. Ich habe es notiert, die Mache bleibt.", {"no_e": True}, "de") == "Das mach ich. Ich hab es notiert, die Mache bleibt.", k.share)
check("no made-up spelling", not look.Look(jo[:10], "de").spell.get("vielleicht") and "nicht" not in look.Look(beh, "de").spell)

# 4 the voice: learns with every message, one step at a time ----------------------------------------------------------------------------------------------------
def taught(lines, lang="de"):
    v = voice.Voice(lang)
    for t in lines: v.add(t)
    return v


kim = [t for _, t in people.KIM]
v, w = taught(jo[:30]), taught(beh)
check("voice: hears its own person", sum(v.hears(t) > w.hears(t) for t in jo[30:]) >= .85 * len(jo[30:]) and sum(w.hears(t) > v.hears(t) for t in beh) == len(beh), [t for t in jo[30:] if v.hears(t) <= w.hears(t)])
few = taught(jo[:4])
check("voice: more messages, clearer", sum(v.beats(v.hears(t)) ** 9 for t in jo[30:]) > sum(few.beats(few.hears(t)) ** 9 for t in jo[30:]))
check("voice: strangers are the zero", abs(sum(v.measure()[3])) < 1e-6 and v.beats(-99) < .01 and v.beats(99) > .99 and .3 < v.beats(0) < .7)
u = voice.Voice("de", v.state()); same = u.hears(jo[33]) == v.hears(jo[33]); u.add(jo[33]); v.add(jo[33])
check("voice: goes on after a restart as if nothing had happened", same and u.weights == v.weights and u.counts == v.counts and u.turn == v.turn == 31 * voice.AGAINST and u.hears(jo[34]) == v.hears(jo[34]))
u = taught(jo[:30]); before = sum(map(u.hears, jo[:30])); [u.add(t) for t in beh * 12]
check("voice: old habits fade", sum(map(u.hears, jo[:30])) < .85 * before and sum(map(u.hears, beh)) / len(beh) > sum(map(u.hears, jo[:30])) / 30, (before, sum(map(u.hears, jo[:30]))))
u = taught(jo[:20]); u.scale = 1.001e-4; x = u.hears(jo[25]); u.weights = voice.array("f", [w / 1.001e-4 for w in u.weights]); u.measured = None; x = u.hears(jo[25]); u.add(jo[25])
check("voice: the scale is folded in before it gets too small", u.scale == 1 and abs(u.hears(jo[25])) < 99, (u.scale, x, u.hears(jo[25])))
check("voice: manner without the subject", voice.blank("mach mal die Heizung auf 21 Grad", voice.Crowd("de").common) == "mach mal die ^ auf # ^", voice.blank("mach mal die Heizung auf 21 Grad", voice.Crowd("de").common))
A, B = (set(v.pieces(f"mach mal den {x} aus")) for x in ("Wurzelbart", "Giebelturm"))
check("voice: same manner, other subject", {p for p in A if p >= voice.SIZE} == {p for p in B if p >= voice.SIZE} and A != B)
rows = [[3, 70000, 131071], [], [0, 1]]
check("voice: strangers are packed without loss", [list(r) for r in voice.unpack(voice.pack(rows))] == rows and len(voice.strangers("de")) == 1300 and max(map(max, voice.strangers("en"))) < 2 * voice.SIZE)
check("voice: no table for this language", voice.Voice("es").hears("dale") == 0 and voice.Crowd("en").about["people"] > 5000)

# 5 moments and habits ---------------------------------------------------------------------------------------------------------------------
m = moments.Moments(v)
for i, (b, t) in enumerate(people.JO[:40]): m.add(t, b, i, v.hears(t))
m.add("mein passwort ist hund123", "Wie lautet das Passwort?", 99)
got = m.find("Der Drucker hat einen Stau, was soll ich tun?", 6)
check("moments: the one that fits comes last", got[-1][3] == 2 and len(got) == 6, [g[0] for g in got])
check("moments: short and long ones", min(g[2] for g in got) <= 5 and max(g[2] for g in got) >= 9, [g[2] for g in got])
check("moments: no passwords", not any("passwort" in g[0] for g in m.find("wie lautet das passwort", 20)))
check("moments: nothing twice", all(g[0] != got[-1][0] for g in m.find("Der Drucker hat einen Stau, was soll ich tun?", 6, fits=lambda t: t != got[-1][0])))
check("no passwords as examples, in any language", all(moments.SECRET.search(t) for t in ("la contraseña es hund", "le mot de passe du wifi", "hasło do wifi", "şifre bu", "пароль от почты")))
rows = [(f"{'jo passt' if i % 3 else 'na toll'}, {s} ist {'mist' if i % 2 else 'gut'}", i) for i, s in enumerate("licht mail zug papier wetter fenster lampe pumpe regal tisch stuhl bett ofen topf".split() * 3)]
rows += [("die Steuererklärung nervt", 7)] * 5 + [("schick die Steuererklärung ab", 8)] * 3
v = taught([t for t, _ in rows]); got = [x for x, _ in habits.expressions(v, rows)]
check("habits: expressions, no subjects", any("passt" in x for x in got) and any("toll" in x for x in got) and not any("Steuer" in x or "licht" in x for x in got), got)
torn = [(f"{a} nie im leben {b}", i) for i, (a, b) in enumerate(zip("das acht reicht sechs klappt der".split(), "oder,halt,ne,sag,wa,mal".split(",")))] + [(f"das {a} hier", 9 + i) for i, a in enumerate("licht regal zelt boot rad".split())]
got = [x for x, _ in habits.expressions(taught([t for t, _ in torn]), torn)]
check("habits: whole phrases", "nie im leben" in got and not {"nie im", "im leben", "nie", "leben"} & set(got), got)
torn = [(f"und {a} wäre es wenn {b} das mal macht", i) for i, (a, b) in enumerate(zip("wie so was wann wo wer".split(), "jan,uli,tom,eva,ina,pia".split(",")))] * 2 + [(f"das {a} hier", 9 + i) for i, a in enumerate("licht regal zelt boot rad".split())]
got = [x for x, _ in habits.expressions(taught([t for t, _ in torn]), torn)]
check("habits: one sentence is one expression", got and all(len({w for w in x.split()} & {w for w in y.split()} - habits.SMALL) <= .5 * min(len(set(x.split()) - habits.SMALL) or 1, len(set(y.split()) - habits.SMALL) or 1) for x in got for y in got if x != y), got)
check("habits: subjects", habits.subjects(v, rows)[0] == "Steuererklärung", habits.subjects(v, rows))
rows = [(f"was wenn wir {a} mal {b}", i) for i, (a, b) in enumerate(zip("den Zug,das Regal,die Mail,den Garten,das Boot,den Keller,die Lampe,das Zelt".split(","), "nehmen,streichen,kürzen,mieten,tauschen,räumen,drehen,flicken".split(",")))] * 2
rows += [(f"der Drucker {x}", 20 + i) for i, x in enumerate("streikt,ist laut,braucht Toner,steht schief,piept,ist weg".split(","))]
v = taught([t for t, _ in rows]); fr = [f for f, _ in habits.frames(v, rows)]
check("habits: frames with open slots", any("was wenn" in f for f in fr) and any("*" in f for f in fr), fr)
check("habits: a frame finds its sentences", habits.pattern("< was wenn *").search("Was wenn morgen alles zu ist") and not habits.pattern("< was wenn *").search("und was wenn morgen") and habits.pattern("mach * aus >").search("mach licht aus!"))
check("ideas: a subject and a habit that never met", ("Drucker", True) in [(s, "was wenn" in f) for s, f, *_ in habits.unmet(v, rows)], [(s, f) for s, f, *_ in habits.unmet(v, rows)])
check("ideas: a manner of speaking is no subject", "Drucker" not in habits.subjects(v, rows, manner=["der Drucker"]))
check("usage", wording.usage("passt", ["das passt mir gut heute abend", "passt"]) == "das passt mir gut heute" and wording.usage("what if", ["ok but what if we go thursday"]) == "ok but what if we go thursday")
check("usage starts with the thought", wording.usage("mach mal", ["passt aber das klingt wie vom amt, mach mal lockerer"]) == "mach mal lockerer")
short = [("jo passt", 1), ("licht aus", 1), ("Noted", 1), ("ok great", 2), ("licht aus", 2), ("jo passt", 3), ("noted", 3), ("ok 21 grad", 3), ("ok 21 grad", 4), ("ok?", 4), ("ok?", 5), ("super", 5)]
check("short reactions, no commands", sorted(wording.reactions(short)) == ["jo passt", "noted"], wording.reactions(short))
check("rare words stay rare", sum(bool(wording.fits([("x", .02, "")], random.Random(i))) for i in range(400)) < 80)


# 6 moves: compared with a norm --------------------------------------------------------------------------------------------------------------
T = moves.Tables("de")
def thinks(lines, lang="de"):
    p = moves.Profile(lang)
    for t in lines: p.add(t)
    return p


doubter = [f"bist du sicher dass {x} stimmt? das glaub ich nicht so ganz" for x in "das,die zahl,der preis,die uhrzeit,das datum,der name,die adresse,die rechnung,der weg,das wetter".split(",")] * 6
thanker = [f"super, vielen dank für {x}!" for x in "die hilfe,den tipp,die liste,das rezept,die karte,den link,die info,das bild,den plan,die mühe".split(",")] * 6
a, b = thinks(doubter), thinks(thanker)
check("moves: the norm knows many people", T.about["people"] >= 200 and moves.Tables("en").about["people"] >= 1000 and len(T.keys) >= 25, (T.about["people"], len(T.keys)))
check("moves: somebody who thanks", b.striking(3)[0][0] == "thank" and b.far("thank") > 2 > a.far("thank"), b.striking(4))
check("moves: somebody who doubts", {"doubt", "proof", "back"} & {k for k, *_ in a.striking(4)}, a.striking(4))
check("moves: nobody is anything after one message", max(abs(thinks(thanker[:1]).far(k)) for k in T.keys) < max(b.far(k) for k in T.keys) / 3)
check("moves: more messages, clearer", thinks(thanker[:5]).far("thank") < thinks(thanker[:20]).far("thank") < b.far("thank"))
check("moves: no table, no opinion", moves.Profile("es").striking() == [] and thinks(["dale"], "es").n == 1)
check("moves: every one has its words in both languages", all(len(x) == 5 and x[1] and x[3] and bool(x[2]) == bool(x[4]) for x in moves.MOVES.values()))


# 7 the few things that need a model, with a scripted one --------------------------------------------------------------------------------------
class Model:
    """plays the Hermes model"""
    def __init__(self): self.fail = self.broken = False; self.asked, self.pen = [], []

    def __call__(self, ins, text, schema, n, heat=None, think=False):
        (self.asked if heat is None else self.pen).append((ins, text))
        if self.fail: raise RuntimeError("model is gone")
        if self.broken: return {"next": 7, "manner": "x", "met": [3, {"prediction": 99, "message": 1}], "answer": None}
        if '"formal"' in ins: return {"formal": ["Ich möchte dir mitteilen: " + x for x in re.findall(r"(?m)^\d+\. (.*)", text)]}
        if "drafts" in schema["properties"]: said = re.findall(r"(?m)^(?:Förmlich|Formal): (.*)", text)[-1]; return {"drafts": [[said.lower()], [said.split(". ")[0].lower().rstrip("."), said.split(". ")[-1].lower().rstrip(".")], ["um 7 dann"], [said.lower() + " falsch gesagt"]]}
        if "same" in schema["properties"]: return {"same": not re.search("falsch gesagt|um 7 dann|fällt nicht aus", text)}
        items = re.findall(r"(?m)^\d+\. (.*)", text.split("Moments:\n")[-1])
        if ins.startswith("You are the digital twin of one particular person and"): return {"next": ["jo passt, mach mal" for _ in items]}
        if ins.startswith("Below are moments"): return {"next": ["Danke, das ist sehr gut." for _ in items]}
        if '"manner"' in ins: return {"manner": [i for i, x in enumerate(items, 1) if not x.startswith(("hast", "wieso", "mach"))]}
        if '"met"' in ins: return {"met": [{"prediction": i, "message": j} for i, p in enumerate(re.findall(r"(?m)^\d+\. (.*)", text.split("Messages:")[0]), 1) for j, m in enumerate(re.findall(r"(?m)^\d+\. (.*)", text.split("Messages:")[1]), 1) if "Zelt" in p and "zelt" in m]}
        if '"answer"' in ins: return {"answer": "jo klar, aber nur mit garantie", "messages": [1, 77]}
        return {"next": [{"because": "x", "message": t} for t in ["Kauf mir ein Zelt für den Garten", "was wenn wir den drucker verschenken"] + [f"noch eine Idee Nummer {i}" for i in range(3)]] + ["x", {"message": None}]}


def fresh(model=None, quiet=9e9):
    clock = [1.7e9]
    tw = engine.Twin(tempfile.mkdtemp(), model or Model(), clock=lambda: clock[0], quiet=quiet)
    tw.now = clock
    return tw


who, day, H = store.person("signal", "+1"), 86400, [{"role": "assistant", "content": "Soll ich?"}, {"role": "user", "content": "x"}]
def hear(text, chat="c", turn="t", s="+1", h=()): return tw.incoming(text, "signal", s, chat, turn, h)
def live(rows, step=7000):
    """the person writes, the assistant has said something before"""
    for i, (b, t) in enumerate(rows):
        tw.now[0] += step; hear(t, "c", f"l{i}", h=[{"role": "assistant", "content": b}, {"role": "user", "content": t}]); tw.done(f"l{i}")


tw = fresh()
check("nothing known: nothing said", hear("jo mach", h=H) is None); tw.done("t")
live(people.JO)
check("counted at once, without a model", tw.mind(who, "de").voice.n == len(tw.store.said(who)) >= 48 and not tw.ask.asked, (tw.mind(who, "de").voice.n, len(tw.store.said(who)), len(tw.ask.asked)))
tw.running.clear(); tw.last = 0
check("learned", tw.learn(who) is True and len(tw.store.rounds(who)) == 1 and not tw.store.fresh(who))
r, sealed = tw.store.rounds(who)[0], tw.store.rows("select * from idea")
check("a handful of calls", len(tw.ask.asked) <= 5, len(tw.ask.asked))
check("likeness measured", r["likeness"] is not None and r["likeness"] > .3, r["likeness"])
guess = next(t for i, t in tw.ask.asked if i.startswith("You are the digital twin of one particular person and"))
check("the test doesn't give the answer away", not any(t in guess for _, t in people.JO[-6:]))
check("predictions sealed, once a day", len(sealed) == 5 and all(i["state"] == "sealed" for i in sealed))
late, early = tw.ear(who, "de")
check("the ear gets better", late > .3 and early > .15 and "Ear: among ten" in tw.command("", "signal", "+1"), (late, early))
tw.now[0] += day; live([("Der Garten ist gemäht.", "jo dann kauf mal ein zelt für den garten")] + people.JO[:9]); tw.last = 0; tw.learn(who)
met = tw.store.rows("select * from idea where state='met'")
check("a prediction came true", len(met) == 1 and "Zelt" in met[0]["text"] and "zelt" in met[0]["met"], met)
check("/twin tells it", "1 of " in tw.command("", "signal", "+1") and "Zelt" in tw.command("", "signal", "+1"), tw.command("", "signal", "+1"))
tw.now[0] += 50 * day; live(people.JO[10:20]); tw.last = 0; tw.learn(who)
check("old predictions are opened", len(tw.store.rows("select * from idea where state='missed'")) >= 5)
again = len(tw.ask.asked); L = tw.learner(who, True); L.sort(who, "de")
check("every expression is sorted only once", len(tw.ask.asked) == again)
p = tw.profile(who, "de")
check("asking phrases stay out of answers", p.favourites and not any(x.startswith(("wieso", "mach", "hast")) for x, *_ in p.favourites), p.favourites)
say = lambda a, s="+1": tw.command(a, "signal", s)
got = say("ask soll ich das rad kaufen?")
check("/twin ask", got.startswith("jo klar, aber nur mit garantie") and "Built on:" in got and got.count("»") == 1, got)
check("/twin ask what?", say("ask") == engine.SAY["en"]["ask"])
got = say("ideas"); n = len(tw.store.rows("select * from idea where state='told'"))
new = learn.fresh(["passt. und noch was, brauch ich da ne matte", "jo dann stell das rad halt in den keller"], [t for _, t in people.JO])
check("ideas: nothing glued together", new == ["jo dann stell das rad halt in den keller"], new)
check("/twin ideas", got.count("»") == 3 and n == 3 and "could have" in got, got)
check("/twin ideas about something", say("ideas garten") and 'about this: "garten"' in tw.ask.asked[-1][0])
hear("und jetzt der drucker", "w", "w1", h=H); tw.done("w1")
check("/twin why", "»" in say("why") and "nothing" in say("why", "+7"), say("why"))
word = p.favourites[0][0]
check("/twin shows the word", word in say(""), (word, say("")))
check("/twin forget with nonsense", all("What exactly" in say(x) for x in ("forget", "forget 77", "forget nonsense")))
check("/twin forget a word", say(f'forget "{word}"').endswith(word.lower()) and word not in [x for x, *_ in tw.profile(who, "de").favourites])
L.sort(who, "de")
check("a forgotten word stays forgotten", word not in [x for x, *_ in card.Profile(tw.store, who, "de", "de", tw.mind(who, "de")).favourites])
ways = tw.mind(who, "de").striking()
check("/twin forget a way", ways and moves.MOVES[ways[0][0]][1] in say("forget 1") and ways[0][0] not in [k for k, *_ in tw.mind(who, "de").striking()], ways)
file = Path(tw.store.path).parent; before = (tw.mind(who, "de").voice.n, tw.mind(who, "de").voice.weights, tw.mind(who, "de").moves.sums)
tw.remember(who); two = engine.Twin(file, tw.ask); m = two.mind(who, "de")
check("what it has learned survives a restart", (m.voice.n, m.voice.weights) == before[:2] and m.moves.sums.keys() == before[2].keys() and len(m.moments.items) == len(tw.mind(who, "de").moments.items))

# 8 engine: who, when, what -------------------------------------------------------------------------------------------------------------------
tw = fresh(); live(people.JO)
c1, c2 = hear("guck mal nach dem drucker", "neu", "a1"), hear("und die heizung", "neu", "a2")
check("the card and the moments that fit", "[Carbon Twin] This is how" in c1 and "Papierstau" in c1 and "This reply in their voice" in c1, c1)
check("afterwards only the moments", len(c2) < len(c1) - 600 and "This is how the person" not in c2 and "Heizung" in c2, c2)
lines = [x for c in (c1, c2) for x in c.split("\n") if x.startswith("»")]
check("no moment twice in a chat", len(lines) == len(set(lines)) == engine.FITTING * 2 - 3, len(lines))
check("the message itself is no moment", not any("guck mal nach dem drucker" in x for x in lines))
texts = [hear(f"mach {i}", "neu", f"b{i}") for i in range(11)]
check("the card comes back once in ten", sum("This is how the person" in x for x in texts) == 1, [len(x) for x in texts])
R = "Die Heizung läuft. Soll ich noch etwas tun?"
soon = tw.pen; tw.pen = lambda *a: None
check("without the pen the reply gets the look", tw.outgoing(R, "a1") == ["die heizung läuft. soll ich noch etwas tun?"], tw.outgoing(R, "a1"))
LETTER = "Hier der Entwurf.\n\nSehr geehrte Frau Kern,\n\nIch komme Später.\n\nMit freundlichen Grüßen\nRobin\n\nPasst das?"
check("... but never a letter to somebody else", (g := tw.outgoing(LETTER, "a1")) and g[0].startswith("hier der entwurf") and LETTER[LETTER.index("Sehr"):LETTER.index("\n\nPasst")] in g[0], g); tw.pen = soon
got = tw.outgoing(R, "a1")
check("with the pen it is said again, without what the check throws out", got in (["die heizung läuft. soll ich noch etwas tun?"], ["die heizung läuft", "soll ich noch etwas tun?"]), got)
check("unknown reply untouched", tw.outgoing("Hallo.", "zzz") is None)
n = tw.mind(who, "de").voice.n; V = '"%s"\n[User sent audio: /x/a.ogg]'
hear(V % "Mach das Licht aus.", "neu", "v1")
check("voice note: the words count, the speech recogniser's full stops don't", tw.store.said(who)[-1]["voice"] == 1 and tw.mind(who, "de").voice.n == n and tw.mind(who, "de").said[-1][0] == "Mach das Licht aus.")
check("voice note: reply untouched", tw.outgoing("Das Licht ist aus.", "v1") is None)
check("other people stay out", hear("Guten Tag", "d", "o1", "+2") is None and tw.outgoing("Hallo.", "o1") is None and len(tw.store.said(store.person("signal", "+2"))) == 1)
hear("ruf mich an", "d", "o2", "+15550100123")
check("no number in the file", b"5550100123" not in Path(tw.store.path).read_bytes())
check("file is private", oct(Path(tw.store.path).stat().st_mode)[-3:] == "600")
hear("doppelt hält besser", "c", "x1"); n = len(tw.store.said(who)); hear("doppelt hält besser", "c", "x2")
check("sent twice counts once", len(tw.store.said(who)) == n)
check("off", "off" in say("off") and hear("noch eins", "c", "y1") is None and tw.outgoing("Hallo du.", "y1") is None)
check("light", "light" in say("light") and hear("noch zwei", "c", "y2") and tw.outgoing("Hallo du.", "y2") is None)
say("full")
check("status", "Look: " in say("") and "/twin" in say("") and "Counted: " in say(""), say(""))
check("status for a stranger", "Nothing learned yet" in say("", "+9"))
check("delete asks first", "/twin delete yes" in say("delete") and tw.store.said(who))
tw.remember(who); say("delete yes")
check("deleted", not tw.store.said(who) and not tw.store.rows("select * from voice where who=?", who) and tw.mind(who, "de").voice.n == 0)
tw.ui, tw.say = "de", engine.SAY["de"]; live(people.JO)
check("everything in German too", "Schriftbild: " in say("") and "So denkst du" in say("") and "In ihrer Stimme" not in say("karte") and "[Carbon Twin] So schreibt" in say("karte"), say(""))

# 9 learning by itself: waits for quiet, stops when somebody writes, survives a dead model, starts with the archive -------------------------------
old = [(1.69e9 + i * 7200, t, b) for i, (b, t) in enumerate(people.JO + people.JO[:10])]
def starter(**kw): return engine.Twin(tempfile.mkdtemp(), Model(), quiet=.3, past=lambda p, s: old if s == "+1" else [], **kw)
def wait():
    for _ in range(100):
        time.sleep(.05)
        if tw.store.rounds(who) and not tw.watcher.is_alive(): break


tw = starter()
check("the archive stays closed until somebody asks", "/twin import" in say("") and "/twin import yes" in say("import") and not tw.older(who) and tw.learn(who) and not tw.store.said(who))
check("asked for: read once", "quiet" in say("import yes") and tw.older(who)); wait()
n = len(tw.store.said(who))
check("and not twice", n >= 40 and say("import yes") == engine.SAY["en"]["read"] and not tw.older(who) and "/twin import learns" not in say(""), n)
check("the whole archive is counted", tw.mind(who, "de").voice.n == n, (tw.mind(who, "de").voice.n, n))
tw.stop(); tw = starter(); t0 = 1.69e9 + 30 * 7200
for i, t in enumerate(("mach mal weiter so", people.JO[29][1])): tw.store.add(who, t, "de", False, "", t0 + i)
tw.mind(who, "de"); tw.start(who, "signal", "+1"); texts = [m["text"] for m in tw.store.said(who)]
check("what was read along is not imported again, and stays the newest", texts.count(people.JO[29][1]) == 1 and texts[-1] == people.JO[29][1] and len(texts) > 25 and tw.mind(who, "de").voice.n == len(texts), (len(texts), texts[-2:]))
tw = starter(auto=True); hear("mach mal weiter so", "c", "t1"); time.sleep(.5)
check("waits while a reply is running", not tw.store.rounds(who))
tw.done("t1"); wait()
check("learned from the archive", len(tw.store.rounds(who)) == 1 and tw.store.get(who, "past") is True, tw.store.rounds(who))
check("nothing lost at the start", tw.store.said(who)[-1]["text"] == "mach mal weiter so", tw.store.said(who)[-1]["text"])
tw.stop(); tw = fresh(); live(people.JO[:30]); tw.last = 0; tw.ask.fail = True
try: tw.learn(who); check("dead model is noticed", False)
except RuntimeError: pass
check("dead model loses nothing", len(tw.store.fresh(who)) == 30 and tw.mind(who, "de").voice.n == 30 and json.loads(tw.store.rows("select state from voice")[0]["state"])["n"] == 30)
tw.ask.fail, tw.ask.broken = False, True
check("nonsense from the model does no harm", tw.learn(who) and tw.store.rounds(who)[0]["likeness"] is None and not tw.store.rows("select * from idea") and say("ask was denn") == engine.SAY["en"]["none"], tw.store.rows("select * from idea"))
tw.ask.broken = False; tw.now[0] += day; live(people.JO[30:45]); tw.running["t"] = tw.clock()
check("stops while somebody writes", tw.learn(who) is False and len(tw.store.fresh(who)) == 15)
tw.running.clear(); tw.last = 0
check("goes on afterwards", tw.learn(who) is True and not tw.store.fresh(who))
o = tempfile.mkdtemp(); c = sqlite3.connect(o + "/twin.db")
c.executescript("""create table said(id integer primary key, who text, ts real, lang text, voice int default 0, text text, before text, average text, other text, round int default 0);
create table trait(id integer primary key, who text, text text); create table round(id integer primary key, who text, ts real, day text, n int, likeness real, news text);
create table setting(who text, key text, value text, primary key(who, key)); insert into trait values(1,'x','y');""")
c.executemany("insert into said(who,ts,lang,text,before,average,round) values(?,?,'de',?,?,'z',1)", [(who, 1.6e9 + i, t, b) for i, (b, t) in enumerate(people.JO)])
c.executemany("insert into setting values(?,?,?)", [(who, "import", "true"), (who, "past", "true"), (who, "lang", '"de"')]); c.commit(); c.close()
tw = engine.Twin(o, Model(), past=lambda p, s: [])
check("a file of version 0.3 moves along", tw.mind(who, "de").voice.n == 48 and len(tw.store.fresh(who)) == 30 and tw.older(who) and tw.profile(who, "de").look, tw.mind(who, "de").voice.n)

# 10 other languages: recognised, and with their own look -----------------------------------------------------------------------------------------
for lang, lines in {"es": ["che y cuál es el más urgente", "no me gusta, hacelo de nuevo", "dale"], "fr": ["non mais c'est pas possible ça", "tu peux le faire pour moi", "ok"], "it": ["ma dai non ci credo", "e adesso cosa faccio", "ok"],
                    "pt": ["não acredito, e agora", "me manda a lista por favor", "beleza"], "nl": ["ik heb geen zin om te koken", "wat is er aan de hand", "ok"], "pl": ["no co ty, nie wierzę", "a co jest na jutro", "ok"],
                    "tr": ["yok artık bu ne", "bana biraz daha göster", "tamam"], "sv": ["jag vet inte vad det är", "kan du göra det nu", "ok"], "id": ["aku tidak tahu", "bisa lebih murah gak", "ok"],
                    "ru": ["я не знаю что это", "а когда он будет", "ок"], "uk": ["я не знаю що це", "а коли він буде", "ок"], "de": ["jo mach mal", "wieso das denn, ging doch gestern noch", "ok"], "en": ["can u check that for me", "why is it so slow", "ok"]}.items():
    now = ""
    for t in lines: now = own.language(t, now)
    check("language " + lang, now == lang, now)
check("one foreign word changes nothing", own.language("la vida loca lol", "en") == "en" and own.language("voll easy, thanks", "es") == "es")
check("im = I'm", own.language("nooo im starving lol", "en") == "en" and own.language("im bad ist noch licht an", "en") == "de")
check("German and English in one chat", [own.language(t, "de") for t in ("what about the second one", "mach mal")] == ["en", "de"])
es = look.Look(["y cuánto sale?", "che lo reservaste?", "uno u otro, da igual", "dale, el lunes"] * 10, "es")
check("Spanish: no opening marks", es.p("no_open") == 1 and "no_open" in es.draw(1) and look.finish("¿Lo reservo? ¡Mirá que quedan 2 mesas!", es.draw(1), "es") == "lo reservo? Mirá que quedan 2 mesas", look.finish("¿Lo reservo? ¡Mirá que quedan 2 mesas!", es.draw(1), "es"))
check("Spanish: no English spellings", es.spell == {}, es.spell)
tw = fresh(); live([("Encontré tres.", f"che y cuál es el más barato de los {i}") for i in range(24)]); tw.last = 0
c1 = hear("che y cuál es mejor", "neu", "e1")
check("Spanish: without a table there is still a look and moments that fit", c1 and "» [… Encontré tres.]" in c1 and tw.learn(who) and "Counted: " in say(""), c1)

# 9 the pen ------------------------------------------------------------------------------------------------------------------------------------
from carbon_twin import chats, pen, store as st_  # noqa: E402
rows = [dict(ts=t, lang="de", voice=v, text=x, before=b) for t, v, x, b in [(0, 0, "bin da", "a"), (20, 0, "wo seid ihr", "a"), (400, 0, "hallo?", "a"), (410, 1, "gesprochen", "a"), (420, 0, "ok gut", "b"), (430, 0, "bis dann", "c")]]
check("messages sent in one go belong together, spoken ones stay out", [t for *_, t in pen.turns(rows)] == ["bin da\nwo seid ihr", "hallo?", "ok gut", "bis dann"], pen.turns(rows))
P = pen.paragraphs("Hallo, das ist fertig.\n\n- eins\n- zwei\n\n```\ncode\n\nmehr code\n```\n\nSoll ich weitermachen?")
check("lists and code stay as they are", [f for _, f in P] == ["say", "keep", "keep", "keep", "say"], P)
kinds = lambda t: [k for _, k in pen.paragraphs(t)]
MAIL = "Hier ist mein Entwurf:\n\nBetreff: Heizung\n\nSehr geehrte Damen und Herren,\n\nseit Samstag ist es kalt. Bitte schicken Sie jemanden.\n\nMit freundlichen Grüßen\nRobin\n\nSoll sie so raus?"
check("a letter to somebody else is not touched", kinds(MAIL) == ["say"] + ["letter"] * 4 + ["say"], kinds(MAIL))
check("... in English too, and without a subject", kinds("Here's a draft.\n\nDear Mrs. Miller,\n\nThank you for your message. We would love to stay.\n\nKind regards,\nRobin\n\nShould I send it?") == ["say"] + ["letter"] * 3 + ["say"])
check("... with the name on its own, without regards, or in one piece", kinds("Dear Ann,\n\nThanks for your message.\n\nI will come.\n\nBest,\n\nRobin\n\nOkay?") == ["letter"] * 5 + ["say"] and kinds("Entwurf:\n\nHallo Frau Kern,\n\nich komme später.\n\nPasst das so?") == ["say", "letter", "letter", "say"] and kinds("Hier ist er:\nHallo Frau Kern,\nich komme später.\nViele Grüße\nRobin") == ["letter"])
check("quoted lines and longer quotations stay", kinds("Vorschlag:\n\n> Guten Tag,\n> ich kündige.\n\nSchreib ihr: „Hi, our flight is delayed, so we will not arrive until ten.“\n\nOkay so?") == ["say", "letter", "letter", "say"])
check("a greeting to the person themselves is no letter", kinds("Guten Morgen! Heute ist es trocken.") == ["say"] and kinds("Hallo Robin, dein Paket ist da.") == ["say"] and kinds("Hi! Done.\n\nAnything else?") == ["say", "say"] and kinds("Guten Morgen!\n\nHeute ist es trocken.") == ["say", "say"])
M = pen.Matrix(); [M.add(t) for t in ("der zug fällt aus", "die heizung läuft", "der kaffee ist leer")]
check("the matrix finds the message with the rare word", max(M.match("fällt der zug morgen aus?").items(), key=lambda x: x[1])[0] == 0 and not M.match("xyz"))
pairs = [(f"Ich habe die Aufgabe {'gern ' * i}erledigt.", f"hab aufgabe\nerledigt {'jo ' * i}".strip()) for i in range(30)]
class Writer:
    def __init__(self, drafts, same=None): self.drafts, self.ok, self.calls = drafts, same, []
    def __call__(self, ins, text, schema, n, heat=None, think=False):
        self.calls.append((ins, text))
        return {"drafts": self.drafts} if "drafts" in schema["properties"] else {"same": self.ok and "nicht" not in text}
W = Writer([["zug um 8:12 fällt aus", "nächster 8:42 gleis 3"], ["zug fällt aus"], ["zug um 8:12 fällt aus", "nächster 8:42 gleis 4"], ["der 8:12 fällt nicht aus nächster 8:42 gleis 3"]], True)
p, Z = pen.Pen(pairs, "de", W), "Der Zug um 8:12 Uhr fällt heute aus. Der nächste fährt um 8:42 Uhr von Gleis 3."
check("only the draft with every number and without a new 'not' is left", p.reply(Z) == ["zug um 8:12 fällt aus", "nächster 8:42 gleis 3"] and len(W.calls) in (2, 3), W.calls[-1][1])
check("the same examples stay in front, so that the server can keep them", p.fixed == pen.Pen(pairs, "de", W).fixed and len(p.fixed) == pen.FIXED and W.calls[0][0].count("Förmlich: ") == pen.FIXED)
W.ok = False; check("no good draft: the agent's own words", p.reply(Z) is None)
for bad_answer in (None, {}, {"drafts": "x"}, {"drafts": [1, [2], []]}): check("an answer of no use changes nothing", pen.Pen(pairs, "de", lambda *a, b=bad_answer: b).reply(Z) is None, bad_answer)
W.ok = True; check("the letter comes out exactly as it went in", (r := p.reply(MAIL.replace("Hier ist mein Entwurf:", Z), str.lower)) and MAIL[MAIL.index("Betreff"):MAIL.index("\n\nSoll")] in r[0] and "zug um 8:12 fällt aus" in r[0], r)
long = Z + "\n\n- Gleis 3\n- Gleis 4"
check("before a list it is said again, the list stays", p.reply(long) == ["zug um 8:12 fällt aus\nnächster 8:42 gleis 3\n\n- Gleis 3\n- Gleis 4"], p.reply(long))
V = pen.Pen(pairs, "de", W).ranked("Ich habe die Heizung angestellt.", [["hab die heizung an"], ["hab heizung angestellt"], ["hab die heizung angestellt"], ["ofen läuft glaub ich"]])
check("the draft most others agree with comes first, the odd one out last", V[0] in (["hab die heizung angestellt"], ["hab die heizung an"]) and V[-1] == ["ofen läuft glaub ich"], V)
check("two versions in one draft are noticed", pen.twice(["ah sorry", "habs falsch verstanden", "waschmaschine oder trockner?", "sorry habs falsch verstanden", "waschmaschine oder trockner?"]) and not pen.twice(["zug um 8:12 fällt aus", "nächster 8:42 gleis 3"]))
many = ["ja", "ok", "das passt so weit", "morgen um acht", "dann bis morgen", "bring brot mit", "und milch", "tschau"]
check("never more than six messages, nothing gets lost", len(pen.few(many)) == pen.MOST and "\n".join(pen.few(many)) == "\n".join(many) and pen.few(many[:3]) == many[:3], pen.few(many))
Y = "Der Zug um 8:12 Uhr fällt heute aus, das tut mir wirklich leid für dich. Der nächste fährt um 8:42 Uhr von Gleis 3, den schaffst du noch."
cut = Y.index(" Der nächste")
check("a longer reply is cut between two sentences, a short one is not", pen.halves(Y) == [Y[:cut], Y[cut + 1:]] and pen.halves("Ja, z. B. morgen. Oder heute.") == ["Ja, z. B. morgen. Oder heute."], pen.halves(Y))
class Half(Writer):
    def __call__(self, ins, text, schema, n, heat=None, think=False):
        if "drafts" not in schema["properties"]: return {"same": True}
        last = text.rsplit("Förmlich: ", 1)[-1]; return {"drafts": [["zug weg"]] if "8:12" in last and "8:42" in last else [["8:12 fällt aus"]] if "8:12" in last else [["kein plan"]]}
check("a second try in two halves; what fails again gets only the look", pen.Pen(pairs, "de", Half([])).reply(Y, str.lower) == ["8:12 fällt aus", Y[cut + 1:].lower()], pen.Pen(pairs, "de", Half([])).reply(Y, str.lower))
check("with too few pairs there is no pen", pen.Pen(pairs[:11], "de", W).reply(Z) is None)
some = [["ja passt"]] * 25 + [["ja", "passt"]] * 5
check("the shape follows the person", (lambda f: f(["ja passt"]) > 3 * f(["ja", "passt"]) > 0)(pen.Pen([("Ja, das passt.", "\n".join(x)) for x in some], "de", W).shape(3)))

d = Path(tempfile.mkdtemp()); (d / "a.txt").write_text("[24.12.25, 18:03:11] Kim: hi wo bist du\n[24.12.25, 18:03:20] Robin Muster: bin gleich da\n[24.12.25, 18:03:40] Robin Muster: noch 5 min\nmit dem rad\n[24.12.25, 18:04:00] Kim: ok\n[24.12.25, 18:04:10] Robin Muster: stell schon mal wasser auf\n[24.12.25, 18:05:10] Robin Muster: mein passwort ist hund123\n[24.12.25, 18:05:30] Robin Muster: Bild weggelassen\n[24.12.25, 18:06:00] Robin Muster: ruf an 0151 23456789\n", encoding="utf-8")
got, choose = chats.mine(d)
check("one chat: it has to ask who the person is", not got and choose == ["Kim", "Robin Muster"], choose)
(d / "b.txt").write_text("12/25/25, 9:03 PM - Robin Muster: see you there then\n12/25/25, 9:04 PM - Lou: great\n", encoding="utf-8")
got, _ = chats.mine(d)
check("two chats: whoever is in both. Only their own messages, no passwords, numbers or notices", [t for _, t in got] == ["bin gleich da\nnoch 5 min\nmit dem rad", "stell schon mal wasser auf", "see you there then"], got)
tw = fresh(); check("import: says where the file has to go", tw.folder in tw.command("import whatsapp", "signal", "+1"))
import shutil  # noqa: E402
[shutil.copy(d / x, tw.folder) for x in ("a.txt", "b.txt")]
check("import: counts them once", " 3 " in tw.command("import whatsapp Robin", "signal", "+1") and " 0 " in tw.command("import whatsapp Robin", "signal", "+1") and len(tw.store.unpaired(who)) == 3)
for i in range(20): tw.store.do("insert into pair(who,lang,ts,own) values(?,?,?,?)", who, "de", i, f"das ist nachricht nummer {i}")
tw.running.clear(); tw.last = 0; tw.practise(who)
check("pairs are made a few at a time", tw.store.paired(who, "de") >= 16 and len(tw.ask.pen) <= 3 and "Pen: " in tw.command("", "signal", "+1"), (tw.store.paired(who, "de"), len(tw.ask.pen)))
hear("wann fährt der zug", "c9", "p1"); sent = tw.outgoing("Der Zug fährt um 7 Uhr. Soll ich dich wecken?", "p1")
check("a new person writes with the pen as soon as there are enough pairs", sent in (["der zug fährt um 7 uhr. soll ich dich wecken?"], ["der zug fährt um 7 uhr", "soll ich dich wecken?"]), sent)
hear("wann fährt er", "c9", "p1b"); one = tw.outgoing("Der Zug fährt um 7 Uhr. Soll ich dich wecken?", "p1b"); check("one message: the history has it all, no note needed", one and "c9" not in tw.sent, (one, dict(tw.sent)))
real_pen, tw.pen = tw.pen, lambda *a: type("W", (), {"reply": lambda self, *a: ["eins", "zwei", "drei"]})()
hear("wann fährt er", "c9", "p1c"); apart = tw.outgoing("Der Zug fährt um 7 Uhr. Soll ich dich wecken?", "p1c", apart=True); tw.sent.clear(); tw.pen = real_pen      # cleared: as after a restart
check("separate messages: the next turn knows all of them, also after a restart", len(apart) == 3 and "eins / zwei / drei" in (hear("ok", "c9", "p1d") or "") and "eins / zwei" not in (hear("ok gut", "c9", "p1e") or ""), apart)
hear("und er", "c9", "p1f"); tw.pen = lambda *a: type("W", (), {"reply": lambda self, *a: ["vier", "fünf"]})(); tw.outgoing("Der Zug fährt um 7 Uhr. Soll ich dich wecken?", "p1f", apart=True); tw.sent.clear(); tw.pen = real_pen
check("... but not in another chat", "vier / fünf" not in (hear("hallo", "c10", "p1g") or "") and "vier / fünf" not in (hear("hallo du", "c9", "p1h") or ""))
N = engine.NOTE; H = [dict(role="system", content="s"), dict(role="user", content="such"), dict(role="assistant", content="", tool_calls=[1]), dict(role="tool", content="x"), dict(role="assistant", content="drei  passt\nnicht"), dict(role="user", content="ok\n\n" + N + "eins / zwei / drei passt nicht\nmehr"), dict(role="assistant", content="gut"), dict(role="user", content="und")]
new = engine.whole(H); check("the history is whole again", new and new[4]["content"] == "eins\nzwei\ndrei  passt\nnicht" and [x for i, x in enumerate(new) if i != 4] == [x for i, x in enumerate(H) if i != 4] and H[4]["content"] == "drei  passt\nnicht", new)
check("... only once, and only if the note fits", engine.whole(new) is None and engine.whole([*H[:4], dict(role="assistant", content="etwas anderes"), *H[5:]]) is None and engine.whole(H[:4] + H[5:]) is None and engine.whole([]) is None)
check("the agent knows that its replies are said again", all("job" in x and w in x["job"] for x, w in ((card.T["de"], "umformuliert"), (card.T["en"], "reworded"))))
check("... also if a machine wrote in between", (engine.whole([*H[:5], dict(role="user", content="Tür offen"), dict(role="assistant", content="ist zu"), H[5]]) or [0] * 5)[4] == new[4])
check("... also in a message with a picture", (engine.whole([*H[:5], dict(role="user", content=[dict(type="text", text=H[5]["content"]), dict(type="image_url", image_url={})])]) or [0] * 5)[4] == new[4])
tw.sent["c9"] = "a / b"; check("the next turn knows what the person has really read", "a / b" in (hear("ja bitte", "c9", "p2") or "") and "a / b" not in (hear("und dann", "c9", "p3") or ""))
tw.ask.broken = True; n = len(tw.store.unpaired(who)); hear("sag noch was", "c9", "p4"); check("a broken model: the reply stays", tw.outgoing("Der Zug fährt um 7 Uhr.", "p4") is None or tw.outgoing("Der Zug fährt um 7 Uhr.", "p4") == tw.outgoing("Der Zug fährt um 7 Uhr.", "p4"))
tw.ask.broken = False; real, thought, said = tw.ask, [], []
def noted(*a, **k): thought.append(k.get("think", False)); return real(*a, **k)
tw.ask = noted
for i, args in enumerate(("think", "denken an", "reasoning off")):
    said.append(tw.command(args, "signal", "+1")); thought.clear(); hear(f"und noch was {i}", "c9", f"t{i}"); tw.outgoing("Der Zug fährt um 7 Uhr. Soll ich dich wecken?", f"t{i}"); said.append(set(thought))
check("/twin think: the pen thinks first until it is switched off again", said[1::2] == [{False}, {True}, {False}] and [("rewording: on" in x) for x in said[::2]] == [False, True, False], said)
tw.command("think on", "signal", "+1"); thought.clear(); tw.running.clear(); tw.last = 0
for i in range(8): tw.store.do("insert into pair(who,lang,ts,own) values(?,?,?,?)", who, "de", 100 + i, f"das ist nochmal nachricht {i}")
tw.practise(who); check("... and learning never does, /twin shows that it is on", thought and not any(thought) and "rewording: on" in tw.command("", "signal", "+1"), thought); tw.command("think off", "signal", "+1"); tw.ask = real
tw.command("off", "signal", "+1"); hear("hallo du da", "c9", "p5"); check("off: nothing is changed", tw.outgoing("Der Zug fährt um 7 Uhr.", "p5") is None)
tw.command("delete yes", "signal", "+1"); check("delete takes the pairs with it", not tw.store.rows("select * from pair"))
print("PROBLEMS:", len(bad))
sys.exit(bool(bad))
