"""WORDS: which expressions are really theirs? Every message also exists the way an average person would have written it (learn.py).
Both say the same thing, so topics cancel out: what only the real person says is their wording, what only the average says is what they leave out."""
import math
import re

WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
HALF_LIFE = 120                     # messages
MOST = 16                           # favourites
DULL = set("""a an the of to in on at and or is are was be it that this for with as der die das den dem des ein eine und oder ist sind war im in am an auf zu zum
zur von mit für es sich i you he she we they me my your ich du er sie wir mein dein mich mir dich dir
it's its that's thats i'm im i've ive i'll he's she's we're they're you're youre out up down off over into from by than through after before between without within per via
aus bei nach vor über unter durch gegen ohne um bis seit wegen pro als wie""".split())


# words that change what is said, not how: a twin that throws in a "maybe" or a "not" would say something else
MEANING = set("""maybe perhaps probably possibly not no never none always almost only nearly about around more less most least again already still yet can could should must may might will would
vielleicht wahrscheinlich möglicherweise eventuell nicht nichts nie niemals kein keine keinen immer fast nur kaum etwa ungefähr mehr weniger wieder schon noch erst kann könnte soll sollte muss darf wird würde
now today tomorrow yesterday if unless else jetzt heute morgen gestern wenn falls sonst
dont don't doesnt doesn't didnt didn't cant can't wont won't isnt isn't nich net nix vllt""".split())


# words that make a very short message a reaction ("ok great") and not a command ("lights off")
REACTION = set("""ok okay okey k ja jo jap jep yep yup yes yea yeah ye no nope nah nein nee nö ne passt danke dankeschön merci thx thanks ty gut super perfekt perfect cool nice great geil mega stark top klasse
klar alles stimmt genau eben egal schade mist krass wow haha hahaha lol lmao noted done fine sure right true exactly exact awesome sweet good gg lfg lets let's sounds love hm hmm hmmm mhm aha achso oh uff puh
na naja leider sorry sry läuft weiter fertig erledigt gerne bitte pls please bravo wtf omg damn crazy verstanden verstehe understood got agreed deal
dale vale listo genial perfecto gracias claro buenísimo obvio jaja jajaja venga guay merci parfait nickel ouais mdr ptdr grazie perfetto certo ottimo dai obrigado obrigada valeu beleza blz perfeito legal kkk
prima bedankt helder dzięki spoko jasne dobra tamam teşekkürler süper aynen harika tack toppen okej makasih siap oke sip mantap wkwk спасибо спс ок хорошо понял супер класс отлично ладно ага дякую добре клас""".split())


def grams(t, most=3):
    """the words and expressions of a text up to this many words, without crossing a sentence"""
    out = set()
    for part in re.split(r"[.!?;:\n,()]+", t.lower().replace("’", "'")):
        w = WORD.findall(part)
        out |= {" ".join(w[i:i + n]) for n in range(1, most + 1) for i in range(len(w) - n + 1)}
    return out


def other(x, bag, squeezed):
    """Would the average person have put it differently? Not if every word that carries something is there anyway ("how to fix it" / "how do i fix it"),
    or the same thing only with another spelling (asp.net / aspnet, its / it's: look.py takes care of apostrophes)."""
    s = x.replace(" ", "").replace("'", "")
    carries = {w.replace("'", "") for w in x.split() if w not in DULL}
    return not carries <= {w.replace("'", "") for w in bag} and not (len(s) > 5 and s in squeezed)


def contrast(rows):
    """rows: (real, average, day), newest last -> favourites [(expression, share of messages, "first" / "last" / "" = where they put it)], left out [expression]"""
    real, avg, used, days, edge, total = {}, {}, {}, {}, {}, 0.0
    for i, (a, b, day) in enumerate(rows):
        g = .5 ** ((len(rows) - 1 - i) / HALF_LIFE); total += g
        said, plain = (set(WORD.findall(t.lower().replace("’", "'"))) for t in (a, b))
        flat_a, flat_b = (re.sub(r"[\W_]+", "", t.lower()) for t in (a, b))
        flow = " ".join(WORD.findall(a.lower().replace("’", "'")))
        for x in grams(a, 5):
            used[x] = used.get(x, 0) + g
            if other(x, plain, flat_b):
                real[x] = real.get(x, 0) + g
                days.setdefault(x, set()).add(day)
                at = edge.setdefault(x, [0, 0])
                at[0] += g * f"{flow} ".startswith(x + " "); at[1] += g * f" {flow}".endswith(" " + x)
        for x in grams(b):
            if other(x, said, flat_a) and not set(x.split()) - DULL & said: avg[x] = avg.get(x, 0) + g         # "do i fix" is not left out by someone who writes "how to fix"
    empty = lambda x: set(x.split()) <= DULL | MEANING or len(x) < 2   # "nie im leben" may stay, "nie" alone may not; a single letter is a label ("part e")
    fav = {x: r for x, r in real.items() if r >= 2.5 and len(days[x]) > 1 and r >= 3 * (avg.get(x, 0) + .4) and not empty(x)}
    out = {x: a for x, a in avg.items() if a >= 4 and a >= .06 * total and used.get(x, 0) <= .1 * a and not set(x.split()) <= DULL}
    def longest(d):         # "let's go" instead of "let's" and "go": the longer expression wins if it is about as frequent; its parts go
        keep = dict(d)
        for x in sorted(d, key=lambda x: -len(x.split())):
            for y in d:
                if x != y and x in keep and y in keep and f" {y} " in f" {x} ":
                    if d[x] >= .7 * d[y]: keep.pop(y)
                    else: keep.pop(x); break
        return keep
    fav, out = longest(fav), longest(out)
    where = lambda x: next((name for name, n in zip(("first", "last"), edge[x]) if n >= .6 * real[x]), "")
    return ([(x, r / total, where(x)) for x, r in sorted(fav.items(), key=lambda x: -x[1])[:MOST]], sorted(out, key=lambda x: -out[x])[:6])


def compare(messages):
    """contrast() for messages from the store"""
    return contrast([(m["text"], m["average"], int(m["ts"] // 86400)) for m in messages])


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


def fits(favourites, dice, length=30, typical=12):
    """which favourites may appear in this reply? A rare one stays rare: the dice decide how often, the model decides where."""
    return [(x, at) for x, p, at in favourites if dice.random() < 1 - math.exp(-p * length / max(4, typical))][:3]
