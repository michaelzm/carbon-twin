"""WORDS: short reactions, how an expression is used, and which one fits this time. (Which expressions are theirs is counted in habits.py.)"""
import math
import re

WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
HALF_LIFE = 120                     # messages

# words that make a very short message a reaction ("ok great") and not a command ("lights off")
REACTION = set("""ok okay okey k ja jo jap jep yep yup yes yea yeah ye no nope nah nein nee nö ne passt danke dankeschön merci thx thanks ty gut super perfekt perfect cool nice great geil mega stark top klasse
klar alles stimmt genau eben egal schade mist krass wow haha hahaha lol lmao noted done fine sure right true exactly exact awesome sweet good gg lfg lets let's sounds love hm hmm hmmm mhm aha achso oh uff puh
na naja leider sorry sry läuft weiter fertig erledigt gerne bitte pls please bravo wtf omg damn crazy verstanden verstehe understood got agreed deal
dale vale listo genial perfecto gracias claro buenísimo obvio jaja jajaja venga guay merci parfait nickel ouais mdr ptdr grazie perfetto certo ottimo dai obrigado obrigada valeu beleza blz perfeito legal kkk
prima bedankt helder dzięki spoko jasne dobra tamam teşekkürler süper aynen harika tack toppen okej makasih siap oke sip mantap wkwk спасибо спс ок хорошо понял супер класс отлично ладно ага дякую добре клас""".split())


def edge(x, rows):
    """do they put it first or last?"""
    at = [f" {' '.join(WORD.findall(t.lower()))} " for t, _ in rows]
    at = [t for t in at if f" {x.lower()} " in t]
    return "first" if sum(t.startswith(f" {x.lower()} ") for t in at) >= .6 * max(1, len(at)) else "last" if sum(t.endswith(f" {x.lower()} ") for t in at) >= .6 * max(1, len(at)) else ""


def reactions(rows, most=6):
    """rows: (text, day), newest last -> the short reactions somebody keeps using: "noted", "ok great" """
    count, days, shape = {}, {}, {}
    for i, (t, day) in enumerate(rows):
        w = WORD.findall(t.lower().replace("’", "'"))
        if not 1 <= len(w) <= 3 or not REACTION & set(w) or re.search(r"\d|[/?]", t): continue
        x = " ".join(w)
        count[x] = count.get(x, 0) + .5 ** ((len(rows) - 1 - i) / HALF_LIFE / 2); days.setdefault(x, set()).add(day); shape[x] = t.strip()
    return [shape[x] for x in sorted(count, key=lambda x: -count[x]) if len(days[x]) > 1][:most]


def usage(x, messages, around=3):
    """how they use an expression: a short piece of one of their messages"""
    rx = re.compile(r"(?:\S+\s+){0,%d}(?<![\w'’])%s(?![\w'’])\S*(?:\s+\S+){0,%d}" % (around - 1, re.escape(x).replace(r"\ ", r"\W+").replace("'", "['’]"), around), re.I)
    start = lambda s: re.split(r"[,.;:!?]\s+(?=.*(?<![\w'’])%s(?![\w'’]))" % re.escape(x).replace(r"\ ", r"\W+").replace("'", "['’]"), s, flags=re.I)[-1]
    found = [start(m[0].strip()) for t in messages if (m := rx.search(t.replace("\n", " "))) and not re.search(r"[/\\_{}<>=]|\d", m[0])]
    return max(found, key=lambda f: (len(f.split()) > len(x.split()) + 1, -abs(len(f.split()) - len(x.split()) - 3)), default="")


def chance(p, length=30, typical=12):
    """somebody does it in the share p of their messages: how likely is it in a reply of this length?"""
    return 1 - math.exp(-p * length / max(4, typical))


def fits(favourites, dice, length=30, typical=12):
    """which favourites may appear in this reply? A rare one stays rare: the dice decide how often, the model decides where."""
    return [(x, at) for x, p, at in favourites if dice.random() < chance(p, length, typical)][:3]
