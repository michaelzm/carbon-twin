"""LOOK: what code can measure in a person's own messages (capitals, end marks, emojis, length, "u" for "you" ...), and the finishing touch
that gives a reply the same look. The finishing touch works on capitals, punctuation, emojis and the habitual spellings listed below. It never touches
anything else, above all no number, link, name in code or quote; if a check says otherwise, the reply goes out untouched."""
import random
import re

HALF_LIFE = 80                      # messages: a message this far back counts half, so old habits fade by themselves
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
PICTURE = (r"[\U0001F000-\U0001FAFF\u2600-\u26FF\u2705\u2728\u274C\u274E\u2753-\u2757\u2763\u2764\u2795-\u2797\u27A1\u2B05-\u2B07\u2B50\u2B55]"
           r"[\uFE0F\U0001F3FB-\U0001F3FF]*")
EMOJI = re.compile(rf"{PICTURE}(?:\u200D{PICTURE})*")
SMILEY = re.compile(r"(?<!\S)(?:[:;=xX]-?[)(DPp3/|]|[:;]'\(|<3|\^\^|xD+)(?!\S)")
SENTENCE = re.compile(r"(?<=[.!?…])[\"“”')]*\s+|\n+")
ASKS = set("""wer was wann wo wie wieso warum weshalb welche welcher welches welchen womit wohin woher kannst könntest kann können soll sollen sollte
hast hat habe ist sind gibt geht machst willst weißt who what whats when where why how which whose can could would should do does did is are was were will
have has any qué cuál cuándo dónde cómo quién cuánto cuánta pourquoi combien comment perché quanto quando onde quem hoe waarom wanneer waar czy dlaczego kiedy gdzie
neden nasıl kaç hur varför när kenapa kapan gimana berapa почему когда где кто сколько зачем чому коли де хто скільки""".split())
# words that are never capitalised inside a German sentence: only these may lose the capital at a sentence start
SMALL_DE = set("""ich du er sie es wir ihr der die das den dem des ein eine einen einem einer eines kein keine keinen und oder aber denn doch weil dass wenn als ob
wie was wer wo wann warum wieso ja nein ne nee jo ok okay okey also dann danach davor da dort hier heute morgen gestern jetzt gleich später bald noch nur auch schon
sehr so nicht nichts mal eben halt eigentlich vielleicht wahrscheinlich leider gerne klar gut super perfekt passt stimmt genau mach mache macht machen habe hab hast
hat haben hatte bin bist ist sind war waren wird werden würde kann kannst können könnte soll sollte muss müssen darf will wollen möchte geht gibt sag sieht schau lass
für mit von vom zu zum zur bei beim aus auf an am im in ins über unter nach vor seit bis ohne gegen um durch hinter neben zwischen alles alle allerdings außerdem
dafür dagegen damit dabei deshalb deswegen trotzdem sonst falls sobald solange während mein meine dein deine sein seine unser unsere euer dieser diese dieses diesen
jeder jede jedes man beide beides mehr weniger etwas einmal zuerst zweitens erstens entweder weder statt laut ab pro kurz""".split())
# habitual spellings: how some people write a common word. Only pairs where the short form means nothing else. a+b = two words
SHORT = {lang: {k.replace("+", " "): v.split(",") for k, v in (x.split(":") for x in t.split())} for lang, t in {
"en": """you:u your:ur please:pls,plz thanks:thx,thanx,tnx because:cuz,bc,coz though:tho although:altho okay:ok,okey yes:yea,yeah,ye,yep,yup people:ppl something:sth,smth,smt someone:sb,smn
really:rly probably:prob,probs,prolly about:abt want+to:wanna let's:lets nothing:nothin message:msg messages:msgs picture:pic pictures:pics tomorrow:tmrw,tmr definitely:defo and:&
kind+of:kinda sort+of:sorta give+me:gimme let+me:lemme""",
"de": """vielleicht:vllt,vlt,vll irgendwie:iwie irgendwas:iwas irgendwo:iwo irgendwann:iwann nicht:nich,net,ned nichts:nix ist:is okay:ok,oki,okey ja:jo,joa,jep,jap,jup,yo,yep nein:nö,nee,nope
gerade:grad,grade jetzt:jz,jtz,etz heute:heut einen:nen einem:nem einer:ner ein+bisschen:bissl,bisl,n+bisschen gibt+es:gibts geht+es:gehts hast+du:haste kannst+du:kannste bist+du:biste
willst+du:willste danke:thx bitte:pls,plz eventuell:evtl eigentlich:eig,eigtl wahrscheinlich:wahrsch,whs und:u,&""" }.items()}
VERB = "hab|mach|geh|sag|denk|glaub|brauch|schau|versteh|find|komm|nehm|bleib|such|schreib|probier|meld|frag|hol|werd|würd|könnt|möcht|hätt|wär"
ICH = re.compile(rf"\b(ich )({VERB})(e?)\b|\b({VERB})(e?)( ich)\b", re.I)            # ich hab, mach ich: without the e
KEEP = re.compile("|".join((
    r"```.*?(?:```|\Z)", r"`[^`\n]*`", r"\$\$.*?\$\$", r"!?\[[^\]\n]*\]\([^)\s]*\)", r"\[\[[^\]\n]*\]\]", r"\[[A-Z][A-Z _:-]+\]", r"<[^<>\s][^<>\n]*>",
    r"(?:https?://|www\.|MEDIA:|file:)\S+", r"[\w.+-]+@[\w-]+\.[\w.]+", r"(?<!\w)[~.]?/[\w.\-]+(?:/[\w.\-]*)*", r"„[^“”\n]*[“”]", r"“[^”\n]*”", r"\"[^\"\n]*\"", r"«[^»\n]*»", r"»[^«\n]*«",
    r"\b[\w-]+\.(?:[a-z]{2,4}|[A-Z]{2,4})\b(?!\s*[A-ZÄÖÜ])",                                  # file names and domains
    r"\S*\d\S*(?:\s?(?:[A-Z]{1,3}|°C|€|%)(?!\w))?",                                        # everything with a digit, and its unit
    r"\b(?=\w*[^\W\d_]\w*[A-ZÄÖÜ])[\w-]*[A-ZÄÖÜ][\w-]*[A-ZÄÖÜa-zäöüß]?[\w-]*\b(?<![a-zäöüß]-)")), re.S)   # WLAN, iPhone, LaTeX


def words(t): return WORD.findall(t)
def sentences(t): return [s for s in SENTENCE.split(t.strip()) if s and WORD.search(s)]


def asks(t):
    """a question, with or without its mark?"""
    t = EMOJI.sub("", t).rstrip()
    w = words(t)
    return t.endswith("?") or bool(w and w[0].lower() in ASKS and len(w) > 2 and not re.search(r"[.!]\s", t))


def measure(t, lang=""):
    """one typed message -> what it shows. 1 yes, 0 no; a habit without an occasion in this message is left out."""
    w, s, m = words(t), sentences(t), {}
    if not w: return m
    bare = EMOJI.sub("", SMILEY.sub("", t)).strip()
    first = re.match(r"\W*([^\W\d_])", t)
    if first and not re.match(r"\W*(?:\S*\d|https?:|\S+@)", t) and not (len(w[0]) > 1 and w[0].isupper()): m["low_start"] = int(first[1].islower())
    if lang == "de" and len(w) > 4: m["low_all"] = int(not any(c.isupper() for x in w if not x.isupper() for c in x))
    if lang in ("", "en") and (i := re.findall(r"(?<![\w'’])[iI](?=['’](?:m|ve|ll|d)\b|\s|$|,)", t)): m["low_i"] = int("I" not in i)
    if len(s) > 1: m["low_next"] = int(sum(bool(re.match(r"\W*[a-zäöü]", x)) for x in s[1:]) * 2 > len(s) - 1)
    if bare and len(w) > 1: m["no_mark" if asks(t) else "no_end"] = int(bare[-1] not in ".!?…" if not asks(t) else not bare.endswith(("?", "?!", "!")))
    m["emoji"], m["shout"], m["dots"] = int(bool(EMOJI.search(t) or SMILEY.search(t))), int("!" in t), int(bool(re.search(r"\.\.|…", t)))
    m["dash"], m["lines"] = int(bool(re.search(r"\s[–—-]\s|\w—\w", t))), int("\n" in t.strip())
    if len(w) > 7: m["comma"] = int("," in t)
    if c := re.findall(r"\b(?:don|doesn|didn|can|won|isn|aren|wasn|couldn|shouldn|wouldn|haven|hasn)(['’]?)t\b|\b(?:that|what|there|it|let)(['’])s\b|\b(?:thats|whats|theres|lets|im|ive)()\b", t, re.I):
        m["no_apostrophe"] = int(not any("".join(x) for x in c))
    if lang == "es" and re.search(r"[?!]", t): m["no_open"] = int(not re.search("[¿¡]", t))
    if lang == "de" and (i := ICH.findall(t)): m["no_e"] = int(not any(x[2] or x[4] for x in i))
    m["words"], m["per_sentence"] = len(w), len(w) / max(1, len(s))
    return m


def neutral(t, lang=""):
    """the standard look, for the average version of a message: capitals at the start of a sentence, a capital I, an end mark"""
    t = re.sub(r"(^\W*|[.!?…]\s+)([a-zäöü])(?=[a-zäöüß]*\b)", lambda m: m[1] + m[2].upper(), t.strip())
    if lang in ("", "en"): t = re.sub(r"(?<![\w'’.])i(?=['’](?:m|ve|ll|d)\b|[\s,]|$)", "I", t)
    return t + ("?" if asks(t) else ".") if t and (t[-1].isalnum() or t[-1] in ")%€") else t


class Look:
    """the measured habits of one person in one language: share of messages that show a habit, newer messages count more"""

    def __init__(self, messages, lang=""):
        """messages: texts, newest last"""
        rows = [measure(t, lang) for t in messages]
        self.lang, self.n, self.share, self.seen, keep = lang, len(rows), {}, {}, 0.5 ** (1 / HALF_LIFE)
        for k in {k for r in rows for k in r}:
            got = [(keep ** (len(rows) - 1 - i), r[k]) for i, r in enumerate(rows) if k in r]
            self.seen[k], total = len(got), sum(g for g, _ in got)
            if k in ("words", "per_sentence"): self.share[k] = self._middle(got)
            else: self.share[k] = sum(g * v for g, v in got) / total
        self.spell = self._spelling(messages, lang, keep)
        self.faces = {}
        for t in messages[-200:]:
            for e in EMOJI.findall(t) + SMILEY.findall(t): self.faces[e] = self.faces.get(e, 0) + 1

    @staticmethod
    def _middle(got):
        """weighted quarter, middle and three-quarter value"""
        got, out, total = sorted(got, key=lambda x: x[1]), [], sum(g for g, _ in got)
        for q in (.25, .5, .75):
            acc = 0
            for g, v in got:
                acc += g
                if acc >= q * total: out.append(v); break
        return out

    @staticmethod
    def _spelling(messages, lang, keep):
        """-> {usual form: (how they write it, share)}, for words they needed at least four times"""
        out, texts = {}, [(keep ** i, t.replace("’", "'")) for i, t in enumerate(reversed(messages))]
        for usual, forms in SHORT.get(lang or "en", {}).items():
            count = {}
            for x in (usual, *forms):
                rx = whole(x.replace("+", " "))
                hits = [(g, len(rx.findall(t))) for g, t in texts]
                count[x], n = sum(g * k for g, k in hits), sum(k for _, k in hits)
                count[x, "n"] = n
            total, best = sum(count[x] for x in (usual, *forms)), max(forms, key=lambda x: count[x])
            if sum(count[x, "n"] for x in (usual, *forms)) >= 4 and count[best] >= .1 * total: out[usual] = (best.replace("+", " "), sum(count[x] for x in forms) / total)
        return out

    def p(self, habit, least=8):
        """share of a habit, or None while there are too few occasions to say anything"""
        return self.share.get(habit) if self.seen.get(habit, 0) >= least else None

    def never(self, habit): return self.seen.get(habit, 0) >= 40 and self.share[habit] < .02

    def draw(self, seed):
        """How often comes from the person, code throws the dice: a habit they show in 60 % of their messages appears in 60 % of the replies."""
        dice, out = random.Random(str(seed)), {}
        for h in ("low_start", "low_next", "low_all", "low_i", "no_end", "no_mark", "no_open", "no_apostrophe", "no_e", "emoji"):
            p, roll = self.p(h), dice.random()
            if p is None: continue
            if h != "emoji": p = 1 if p > .85 else 0 if p < .15 else p
            out[h] = roll < p
        out["spell"] = {usual: form for usual, (form, p) in self.spell.items() if dice.random() < (1 if p > .85 else p)}
        out["no_emoji"], out["no_shout"], out["no_dash"] = self.never("emoji"), self.never("shout"), self.never("dash")
        return out


def whole(x):
    """finds an expression as whole words"""
    return re.compile(r"(?<![\w'’&])(?<!\d )" + re.escape(x).replace(r"\ ", r"\s+").replace("'", "['’]") + r"(?![\w'’&])", re.I if len(x) > 1 else 0)


def spelled(t, draw):
    """writes the drawn words the way the person writes them"""
    if draw.get("no_e"): t = ICH.sub(lambda m: m[1] + m[2] if m[1] else m[4] + m[6], t)
    for usual, form in sorted((draw.get("spell") or {}).items(), key=lambda x: -len(x[0])):
        t = whole(usual).sub(lambda m: form[0].upper() + form[1:] if m[0][0].isupper() and not usual[0].isupper() else form, t)
    return t


def finish(text, draw, lang="", own=frozenset()):
    """The layer over the finished reply: gives it the drawn look. `own`: words the person writes in small letters."""
    kept = []
    def keep(m): kept.append(m[0]); return chr(0xE000 + len(kept) - 1)
    if not text.strip() or len(text) > 12000 or any("\uE000" <= c <= "\uF8FF" for c in text): return text
    t = KEEP.sub(keep, text)
    if len(kept) > 6000: return text
    if draw.get("no_emoji") and WORD.search(t): t = re.sub(rf"[ \t]?(?:{EMOJI.pattern})", "", t); t = re.sub(r"(?m)^[ \t]+(?=\S)(?![-*•\d])", "", t) if text[:1] != " " else t
    if draw.get("no_dash"): t = re.sub(r"(?<=[^\W\d_\uE000-\uF8FF])\s?[–—]\s?(?=[^\W\d_])", ", ", re.sub(r"(?<=\w) [–—] (?=[^\W\d_])", ", ", t))
    if draw.get("no_shout"): t = re.sub(r"!+(?=\s|$)", ".", t)
    out = []
    for line in t.split("\n"):
        head = re.match(r"\s*(?:[-*•>]\s+|\d+[.)]\s+)*(?:\*\*|__)?", line)[0]
        body = line[len(head):]
        if not WORD.search(body) or re.match(r"\s*(?:#|\|)", line): out.append(line); continue
        out.append(head + _line(body, draw, lang, own))
    back = lambda x: re.sub("[\uE000-\uF8FF]", lambda m: kept[ord(m[0]) - 0xE000], x)
    t = "\n".join(out)
    if not same(text, back(t)): return text
    return back(spelled(t, draw))


def _line(s, draw, lang, own):
    small = lambda w: lang != "de" or w.lower() in SMALL_DE or w.lower() in own
    def lower_first(x):
        m = re.match(r"([^\w\uE000-\uF8FF]*)([^\W\d_]+)", x)
        return x if not m or not m[2][0].isupper() or (len(m[2]) > 1 and m[2].isupper()) or not small(m[2]) else x[:m.start(2)] + m[2][0].lower() + x[m.start(2) + 1:]
    if draw.get("low_all"): s = s.lower()
    else:
        parts = re.split(r"((?<=[.!?…])\s+)", s)
        for i in range(0, len(parts), 2):
            if draw.get("low_start" if i == 0 else "low_next"): parts[i] = lower_first(parts[i])
        s = "".join(parts)
    if draw.get("low_i") and lang != "de": s = re.sub(r"(?<![\w'’.])I(?=['’](?:m|ve|ll|d)\b|[\s,]|$)", "i", s)
    if draw.get("no_apostrophe"): s = re.sub(r"\b(\w+n)['’]t\b|\b([Ii])['’](m|ve)\b|\b([Tt]hat|[Ww]hat|[Tt]here|[Ll]et)['’]s\b", lambda m: m[0].replace("'", "").replace("’", ""), s)
    if draw.get("no_open"): s = re.sub("[¿¡]", "", s)
    if draw.get("no_end"): s = re.sub(r"(?<![.\s])(?<!\b\w)(?<!usw)(?<!etc)(?<!bzw)\.((?:\*\*|__)?\s*)$", r"\1", s)
    if draw.get("no_mark"):
        last = re.split(r"(?<=[.!?…])\s+", s.rstrip())[-1]
        if last.endswith("?") and (w := words(last)) and w[0].lower() in ASKS: s = s.rstrip()[:-1]
    return s


def same(a, b):
    """nothing but look has changed: same letters and digits in the same order, same numbers, same links"""
    letters = lambda x: re.sub(r"[\W_]+", "", EMOJI.sub("", x)).casefold()
    figures = lambda x: [f.strip(".,;:!?()*") for f in re.findall(r"\S*\d\S*|\S+://\S+", EMOJI.sub(" ", x))]
    return letters(a) == letters(b) and figures(a) == figures(b)

