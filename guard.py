"""The guard: is a draft of the pen still true to the reply? Plain code, no model, a fraction of a millisecond.

It only refuses what code can be sure of: a number, a clock time or a link that is gone, and a number, time, link or name that wasn't there. Everything else ("no umbrella
needed" -> "you can go without") is a question for the model, see pen.py. Whoever says "half past three" for 15:30 is understood. A draft that fails is thrown away, not repaired."""
import re
import zlib
from array import array
from functools import lru_cache
from pathlib import Path

COUNT = {"de": "null ein|eins zwei|zwo drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig",
         "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty"}
VALUE = {lang: {w: n for n, ws in enumerate(t.split()) for w in ws.split("|")} for lang, t in COUNT.items()}
VALUE["de"].update({w + e: n for n, w in enumerate("erst zweit dritt viert fünft sechst siebt acht neunt zehnt elft zwölft".split(), 1) for e in ("e", "en", "er", "es", "em")})
VALUE["en"].update({w: n for n, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split(), 1)})
VALUE["de"].update(dreißig=30, vierzig=40, fünfzig=50, hundert=100, tausend=1000)
VALUE["en"].update(thirty=30, forty=40, fifty=50, hundred=100, thousand=1000)
N = {lang: r"(\d{1,2}|" + "|".join(sorted((w for w, n in v.items() if 0 < n <= 12), key=len, reverse=True)) + r")(?![\w])" for lang, v in VALUE.items()}
# clock times: (pattern, minutes of the day from the groups). Read and cut out one after the other, so that no number is read twice
CLOCK = {"de": [(rf"\b(\d{{1,2}}|fünf|zehn|zwanzig)\s+(?:minuten\s+|min\s+)?(vor|nach)\s+halb\s+{N['de']}", lambda n, g: 60 * n(g[2]) - 30 + n(g[0]) * (-1 if g[1] == "vor" else 1)),
                (rf"\bhalb\s+{N['de']}", lambda n, g: 60 * n(g[0]) - 30), (rf"\b(?:dreiviertel|3/4)\s+{N['de']}", lambda n, g: 60 * n(g[0]) - 15),
                (rf"\bviertel\s+(vor|nach)\s+{N['de']}", lambda n, g: 60 * n(g[1]) + (-15 if g[0] == "vor" else 15)), (rf"\bviertel\s+{N['de']}", lambda n, g: 60 * n(g[0]) - 45),
                (rf"\b(\d{{1,2}}|fünf|zehn|zwanzig)\s+(?:minuten\s+|min\s+)?(vor|nach)\s+{N['de']}(?!\s*(?:tag|woche|monat|jahr|stund|minut|uhr\w))", lambda n, g: 60 * n(g[2]) + n(g[0]) * (-1 if g[1] == "vor" else 1)),
                (r"(?<![\d.,])([01]?\d|2[0-4])[:.]([0-5]\d)\s*(?:uhr|h)\b", lambda n, g: 60 * int(g[0]) + int(g[1])), (r"(?<![\d.,:])([01]?\d|2[0-4]):([0-5]\d)(?![\d:])", lambda n, g: 60 * int(g[0]) + int(g[1])),
                (r"\b(\d{1,2})\s*uhr\s*([0-5]\d)\b", lambda n, g: 60 * int(g[0]) + int(g[1])), (rf"\b{N['de'][:-9]})\s*uhr\b", lambda n, g: 60 * n(g[0]))],
         "en": [(rf"\bhalf\s+past\s+{N['en']}", lambda n, g: 60 * n(g[0]) + 30), (rf"\b(?:a\s+)?quarter\s+(past|after|to|before)\s+{N['en']}", lambda n, g: 60 * n(g[1]) + (15 if g[0] in ("past", "after") else -15)),
                (rf"\b(\d{{1,2}}|five|ten|twenty)\s+(?:minutes?\s+|mins?\s+)?(past|to)\s+{N['en']}", lambda n, g: 60 * n(g[2]) + n(g[0]) * (1 if g[1] == "past" else -1)),
                (r"(?<![\d.,])([01]?\d|2[0-4])[:.]([0-5]\d)\s*[ap]\.?m\b\.?", lambda n, g: 60 * int(g[0]) + int(g[1])), (r"(?<![\d.,:])([01]?\d|2[0-4]):([0-5]\d)(?![\d:])", lambda n, g: 60 * int(g[0]) + int(g[1])),
                (rf"\b{N['en'][:-9]})\s*(?:[ap]\.?m\b\.?|o['’]?\s?clock)", lambda n, g: 60 * n(g[0]))]}
SAME = {"de": [(r"\b(?:anderthalb|eineinhalb|1\s?½)(e[nrsm]?)?\b", "1,5"), (r"\bzweieinhalb\b|\b2\s?½", "2,5"), (r"\bdreieinhalb\b|\b3\s?½", "3,5"), (r"\bviereinhalb\b", "4,5"), (r"\bdreiviertel\s?(?:stunde|std)\b", "45 min"),
               (r"\bviertel\s?(?:stunde|std)\b", "15 min"), (r"\b(?:eine[r]?\s+|ne[r]?\s+)?halben?\s+(?:stunde|std|h)\b", "30 min"), (r"\bmitternacht\b", "0 uhr"), (r"\b24\s*uhr\b", "0 uhr")],
        "en": [(r"\b(?:one|1) and a half\b|\ban hour and a half\b", "1.5"), (r"\b(?:two|2) and a half\b", "2.5"), (r"\b(?:three|3) and a half\b", "3.5"), (r"\bthree quarters of an hour\b", "45 min"), (r"\b(?:a )?quarter of an hour\b", "15 min"),
               (r"\bhalf an hour\b|\ba half hour\b|\bhalf hour\b", "30 min"), (r"\bmidnight\b", "12 am"), (r"\bnoon\b", "12 pm")]}      # the same amount in other words: both texts are brought to one form first
UNITS = set("""minute minuten stunde stunden sekunde sekunden tag tage tagen woche wochen monat monate monaten jahr jahre jahren gramm kilo kilogramm liter milliliter meter kilometer grad euro cent prozent stück uhr stock etage stockwerk std min sek floor gigabyte megabyte terabyte
minutes hours seconds grams degrees percent euros dollars gigabytes""".split())                      # "40 min", "500g", "21°": people shorten them, so they are never missing
MONTHS = [re.compile(rf"\b(?:{m})") for m in "jan|jän,feb,mär|mar(?:ch)?\\b|mrz,apr,mai\\b|may\\b,jun,jul,aug,sep,okt|oct,nov,dez|dec".split(",")]


def months(t):
    """numbers of the months named in words: \"5. Januar\" is the same day as \"5.1.\""""
    return {n for n, m in enumerate(MONTHS, 1) if m.search(t.lower())}


def typed(t, said):
    """the way people type times: 20.30, 8;12, 1530 instead of 20:30, 8:12, 15:30. Only read like that if the reply holds this very time"""
    for m in said:
        for h in {m // 60, m // 60 + 12, 12 if m < 60 else m // 60}: t = re.sub(rf"(?<![\d.,:]){h}\s?(?:[.;,h]\s?)?{m % 60:02}(?![\d€%]|[.,]\d)(?:\s?h\b)?", f"{h}:{m % 60:02}", t) if m % 60 else t
    return t


ENDS = {"de": ("s", "n", "en", "e", "er", "es", "em", "in", "innen", "t", "te", "ten"), "en": ("s", "es", "ed", "d", "ing", "ly", "er")}
LINK = re.compile(r"https?://[^\s<>\"')\]]+|www\.[^\s<>\"')\]]+|[\w.+-]+@[\w-]+\.[\w.]+")
ODD = re.compile(r"[^\u0000-\u024F\u1E00-\u1EFF\u2000-\u2BFF\u3000-\u303F\uFE00-\uFE0F\U0001F000-\U0001FAFF\U000E0000-\U000E007F]|\[link\]|@name\b")        # letters of other scripts, placeholders


@lru_cache(maxsize=4)
def crowd(lang):
    """fingerprints of the words that at least three of the strangers used -> 1 = common, 2 = written like a name"""
    f, a = Path(__file__).with_name("crowd") / f"{lang}.words", array("I")
    if f.exists(): a.frombytes(f.read_bytes())
    return {x & 0xFFFFFFFC: x & 3 for x in a}


def kind(w, lang):
    """None = nobody uses this word, 0 = a few people do, 1 = common, 2 = rare and always with a capital, 3 = a name everybody knows"""
    return crowd(lang).get(zlib.crc32(w.encode()) & 0xFFFFFFFC)


def times(t, lang):
    """-> (clock times as minutes of a twelve-hour dial, the text without them)"""
    out, t = set(), t.lower()
    n = lambda w: VALUE[lang][w] if w in VALUE[lang] else int(w)
    for pattern, minutes in CLOCK[lang]:
        def read(m):
            out.add(minutes(n, m.groups()) % 720)
            return " · "
        t = re.sub(pattern, read, t)
    return out, t


def numbers(t, lang):
    """-> (numbers in digits, numbers in words); 1.200 and 1,200 are both 1200"""
    t = re.sub(r"(?<=\d)[.,'’](?=\d{3}(?!\d))", "", t)
    return {int(x) for x in re.findall(r"\d+", t)}, {n for w, n in VALUE[lang].items() if w not in ("ein", "one", "null", "erste", "ersten", "erster", "erstes", "erstem", "first", "second") and re.search(rf"\b{w}\b", t)}


def built(w, lang, depth=2):
    """a German compound of common words (Heizungsventil) is a thing and not a name"""
    is_ = lambda x: kind(x, lang) == 1
    first = lambda x: any(is_(y) for y in (x, x.rstrip("s"), x + "e", x + "en"))
    return any(first(w[:i]) and (inflected(w[i:], lang) or w[i] == "s" and inflected(w[i + 1:], lang) or depth > 1 and len(w) - i > 5 and built(w[i:], lang, depth - 1)) for i in range(3, len(w) - 2))


def inflected(w, lang, least=1):
    """the word itself or its stem is known"""
    return any((k := kind(x, lang)) is not None and least <= k < 2 for x in [w] + [w[:-len(e)] for e in ENDS[lang] if w.endswith(e) and len(w) - len(e) > 3])


def names(t, lang):
    """names, products, places in a draft. Its author may write everything small, and a capital at the start of a sentence says nothing"""
    out = set()
    for m in re.finditer(r"[^\W\d_]{3,}", t):
        w, k = m[0].lower(), kind(m[0].lower(), lang)
        if w in UNITS: continue
        if k is not None and k > 1:                                     # a name many people write, or a rare word that always has its capital
            if k == 3 or lang == "en" or not built(w, lang): out.add(m[0])
            continue
        start = not (b := t[:m.start()].rstrip()) or b[-1] in ".!?:–-•\"“„(" or "\n" in t[len(b):m.start()]
        if m[0][0].isupper() and not start and (lang == "en" or not inflected(w, lang, 0) and not built(w, lang)): out.add(m[0])
    return out


def level(t, lang):
    for a, b in SAME[lang]: t = re.sub(a, b, t, flags=re.I)
    return t


def changed(said, draft, lang):
    """what is missing in the draft or new in it; [] = fine"""
    lang, out = lang if lang in VALUE else "en", []
    if re.search(r"\bmidnight\b|\b12 ?am\b|mitternacht", said.lower()) and re.search(r"\bnoon\b|\b12 ?pm\b|\bmittags?\b", draft.lower()): out.append("midnight became noon")
    said, draft = level(said, lang), level(draft, lang)
    if re.search(r"\b(?:beide\w*|zwei\w*|erste\w*|both|two|first|second)\b", said.lower()): draft = re.sub(r"(?<![\d.,:])[123]\.(?=\s*[A-Za-zÄÖÜäöü\n]|\s*$)", "", draft)      # "das 2. ist besser" counts nothing
    if ODD.search(draft) and not ODD.search(said): return ["not a word"]
    a, said_ = times(said, lang)
    b, draft_ = times(typed(draft, a), lang)
    (x, xw), (y, yw) = numbers(said_, lang), numbers(draft_, lang)
    hour = lambda t: {t // 60 or 12, t // 60 + 12} if t % 60 == 0 else set()                                  # 18:00 may be "6" or "18"
    dial = lambda n: 60 * (n % 12) if n <= 24 else -1
    out += [f"time {t // 60}:{t % 60:02} missing" for t in a - b if not hour(t) & (y | yw)]
    out += [f"new time {t // 60}:{t % 60:02}" for t in b - a if not hour(t) & (x | xw)]
    out += [f"number {n} missing" for n in x if n and n not in y | yw | months(draft) and dial(n) not in b]
    out += [f"new number {n}" for n in y if n not in x | xw | months(said) and dial(n) not in a and not (n == 1 and re.search(r"\b(?:ein\w*|an?|one)\b", said.lower()))]
    out += ["link missing" for u in LINK.findall(said) if u.rstrip(".,;:!?") not in draft] + ["new link" for u in LINK.findall(draft) if u.rstrip(".,;:!?") not in said]
    return out + [f"new name {w}" for w in names(draft, lang) if w.lower()[:max(4, len(w) - 2)] not in said.lower()]
