"""The pen: the agent decides WHAT is said, the pen says it the way the person types it.

It has pairs: how an assistant would put something, and how the person really wrote it. For every reply it
  1 looks up   the pairs whose formal side is most like the reply (a matrix of words x messages, plain counting)
  2 writes     three to six drafts in one call, with those pairs in front of the model
  3 chooses    the draft the others agree with most (consensus, known from machine translation as minimum Bayes risk). An odd one out is wrong more often.
               Length, number of messages and the person's own words count too, so that agreeing doesn't mean becoming tame
  4 checks     plain code (guard.py) refuses a draft that loses or changes a number, a time or a link; the model, asked anew, one that says
               something else. Then it is the next one's turn. If all fail, a longer reply is said in two halves.
If no draft is good enough, the agent's own words go out."""
import math
import re
import time
from collections import Counter, defaultdict

from . import guard

ENOUGH, FIXED, FOUND, TRIES, MOST = 12, 6, 12, 3, 6                  # pairs before it starts · always the same examples · looked-up ones · drafts checked at most · messages per reply
PATIENCE = 10                                                         # seconds after which a reply is not tried again in two halves: somebody is waiting
AGREE, OWN = 25, .5                                         # what counts when choosing: how much the other drafts agree · each word that is theirs and not the agent's
PAUSE = 180                                                   # seconds between two messages that still belong together
LEAVE = re.compile(r"```|^\s*\|.+\|\s*$|^\s{0,3}#{1,6}\s", re.M)     # code, tables, headings: nobody types these by hand, they stay as they are
LIST = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+", re.M)
QUOTE = re.compile(r"^\s*>|[„“”\"»«](?:[^\s„“”\"»«]+\s+){7,}[^\s„“”\"»«]+[„“”\"»«]", re.M)                    # a quoted line, or eight words and more in quotation marks
START = re.compile(r"^\W{0,3}(?:(?:betreff|subject|an|to|von|from|re)\b\W{0,3}:|(?:sehr geehrte|guten (?:tag|morgen|abend)|hallo|hi|hey|hello|dear|liebe[rs]?|moin|servus)\b[^\n!?]{0,60}[,!]\s*$)", re.I | re.M)      # the first line of a letter
END = re.compile(r"^\W{0,3}(?:mit (?:freundlichen|besten|lieben|herzlichen) grüßen|(?:viele|beste|liebe|freundliche|herzliche|schöne) grüße|lg|vg|mfg|gruß|(?:kind|best|warm)(?: regards| wishes)?|regards|sincerely|yours(?: \w+)?|cheers|(?:many )?thanks(?: so much| a lot| again| in advance)?|thank you|danke(?: dir| euch| ihnen| schön| im voraus)?)\s*(?:[,!.]\s*)?(?:\w+(?: \w+)?\s*)?$", re.I | re.M)
WORD = re.compile(r"[^\W_]+")
HEAD = {
"de": """Du schreibst Mitteilungen so um, wie Ben sie selbst in WhatsApp tippt. Der Inhalt bleibt immer gleich: dieselben Angaben, dieselben Personen (ich bleibt ich, du bleibt du), Fragen bleiben Fragen, nichts beantworten, nichts dazuerfinden. Ben schickt oft mehrere kurze Nachrichten hintereinander. Ton, Länge, Wörter, Groß- und Kleinschreibung und Satzzeichen genau wie in den Beispielen.""",
"en": """You rewrite messages the way Ben types them himself in WhatsApp. The content always stays the same: the same details, the same people (I stays I, you stays you), questions stay questions, answer nothing, make nothing up. Ben often sends several short messages in a row. Tone, length, words, capitals and punctuation exactly as in the examples."""}
TASK = {
"de": "Schreib {n} voneinander unabhängige Fassungen, wie Ben sie an verschiedenen Tagen tippen könnte. JSON: {{\"drafts\": [[\"erste Nachricht\", \"zweite Nachricht\"], ...]}}, jede Fassung ist eine Liste ihrer einzelnen Nachrichten.",
"en": "Write {n} versions independent of each other, the way Ben could type them on different days. JSON: {{\"drafts\": [[\"first message\", \"second message\"], ...]}}, every version is a list of its single messages."}
SIDES = {"de": ("Förmlich", "Ben"), "en": ("Formal", "Ben")}
SAME = {
"de": """A ist eine Nachricht. B soll dieselbe Nachricht sein, nur so, wie sie ein Mensch lässig in WhatsApp tippt ("/" trennt einzelne Nachrichten, die er hintereinander schickt). Der Empfänger liest nur B. Weiß und glaubt er danach dasselbe Wichtige wie nach A?
Erlaubt: Höflichkeit, Floskeln und Nebensächliches weglassen, kürzer, andere Reihenfolge, Umgangssprache, Dialekt, Tippfehler, Kleinschreibung, fehlende Satzzeichen und fehlendes "ich" ("hab gemacht" = ich habe gemacht), Uhrzeiten und Einheiten anders geschrieben.
Falsch ist B, wenn
- die Rollen vertauscht sind: wer etwas tut, hat, will oder soll ("erinner mich" statt "ich erinnere dich", "hab ich noch" statt "hast du noch"),
- aus einer Frage eine Aussage wird oder aus einer Aussage eine Frage, oder B auf A antwortet, statt es zu sagen,
- eine Frage, ein Angebot, eine Bedingung, eine Warnung oder die Hauptsache fehlt,
- Ja und Nein, Rat dafür und Rat dagegen, sicher und vielleicht, erledigt und geplant verwechselt sind,
- etwas dazuerfunden ist, das A nicht sagt,
- B kein verständliches Deutsch ist.
JSON: {"same": true oder false}

A: Ich habe dir den Link geschickt. Sag mir bitte bis morgen Bescheid.
B: hab dir den link geschickt / sag bis morgen bescheid
{"same": true}
B: hast du mir den link geschickt?
{"same": false}
A: Solange es trocken bleibt, kannst du mit dem Rad fahren.
B: bleibt trocken / kannst mit dem rad fahren
{"same": false}
B: wenns trocken bleibt kannst mitm rad fahren
{"same": true}
A: Soll ich morgen noch einmal bei der Werkstatt anrufen?
B: muss ich morgen nochmal bei der werkstatt anrufen?
{"same": false}""",
"en": """A is a message. B is meant to be the same message, only the way a person types it casually in WhatsApp ("/" separates single messages sent one after the other). The reader sees only B. Do they then know and believe the same important things as after A?
Allowed: leaving out politeness, filler and side details, shorter, another order, slang, dialect, typos, small letters, missing punctuation and a missing "I" ("got it done" = I got it done), times and units written differently.
B is wrong if
- the roles are swapped: who does, has, wants or should do something ("remind me" instead of "I'll remind you", "I still have" instead of "you still have"),
- a question becomes a statement or a statement a question, or B answers A instead of saying it,
- a question, an offer, a condition, a warning or the main point is missing,
- yes and no, advice for and against, certain and maybe, done and planned are mixed up,
- something is made up that A does not say,
- B is not understandable English.
JSON: {"same": true or false}

A: I have sent you the link. Please let me know by tomorrow.
B: sent you the link / lmk by tmrw
{"same": true}
B: did you send me the link?
{"same": false}
A: As long as it stays dry, you can take the bike.
B: its staying dry / take the bike
{"same": false}
B: if it stays dry you can take the bike
{"same": true}
A: Should I call the garage again tomorrow?
B: do i have to call the garage again tomorrow?
{"same": false}"""}
FORMAL = {
"de": """Jemand hat in privaten Chats getippt, was unten steht ("/" trennt einzelne Nachrichten). Sag jedes davon genauso, wie es ein KI-Assistent sagen würde: freundlich, sachlich und in ganzen Sätzen. Jede Aussage bleibt drin, dieselbe Person tut dasselbe (ich bleibt ich, du bleibt du), eine Frage bleibt eine Frage. Nichts dazuerfinden, nichts erklären, nichts beantworten. Ist etwas unklar, bleibt es genauso unklar.
JSON: {"formal": ["...", ...]}, ein Eintrag je Nummer, in derselben Reihenfolge.""",
"en": """Somebody typed what is below in private chats ("/" separates single messages). Say each of them exactly the way an AI assistant would: friendly, factual and in full sentences. Every statement stays in, the same person does the same thing (I stays I, you stays you), a question stays a question. Do not add, explain or answer anything. If something is unclear, it stays just as unclear.
JSON: {"formal": ["...", ...]}, one entry per number, in the same order."""}
TEXTS = {"type": "array", "items": {"type": "string"}}
def thing(name, what): return {"type": "object", "properties": {name: what}, "required": [name]}


PROPER = re.compile(r"[A-ZÄÖÜ0-9].*[.!?]$", re.S)
def words(t): return WORD.findall(t.lower())
def one(t, n=600): return re.sub(r"\s+", " ", t).strip()[:n]
def flat(messages): return " / ".join(one(m) for m in messages)
def digits(t): return set(re.findall(r"\d+", t))


def many(n): return max(3, min(6, 160 // (n + 5)))            # six drafts of a short reply, three of a long one: somebody is waiting, and three are nearly as good
def pieces(t, k=4): t = f" {one(t.lower(), 4000)} "; return Counter(t[i:i + k] for i in range(len(t) - k + 1))
def alike(a, b): return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))


def few(messages):
    """at most MOST messages: of the others the shortest neighbours become one, with a line break"""
    out = list(messages)
    while len(out) > MOST:
        i = min(range(len(out) - 1), key=lambda i: len(out[i]) + len(out[i + 1])); out[i:i + 2] = [out[i] + "\n" + out[i + 1]]
    return out


def halves(text):
    """a longer passage in two parts, cut between two sentences near the middle; a short one stays whole"""
    cuts = [m.end() for m in re.finditer(r"[.!?][\"“”)]?\s+(?=[\"„“(]?[A-ZÄÖÜ])", text)]
    if len(text.split()) < 20 or not cuts: return [text]
    at = min(cuts, key=lambda c: abs(c - len(text) / 2)); return [text[:at].strip(), text[at:].strip()]


def twice(messages):
    """does it say the same thing two times? (two versions that slipped into one draft)"""
    sets = [set(words(m)) for m in messages]
    return any(len(a & b) >= .6 * min(len(a), len(b)) for i, a in enumerate(sets) for b in sets[:i] if min(len(a), len(b)) >= 3)


def paragraphs(reply):
    """[(text, kind)]: "say" = may be said again · "long" = too long for that, only gets the person's look · "keep" = code, tables, lists · "letter" = a mail or a message
    to somebody else, or a longer quotation. The pen is for the chat: what goes to other people stays exactly as the agent wrote it"""
    blocks, out, code, letter = re.split(r"\n\s*\n", reply.strip()), [], False, 0
    for i, block in enumerate(blocks):
        fence, last = block.count("```"), len(blocks) - 1
        if not letter and not code and (m := START.search(block)):
            end = max((k for k in range(i, last + 1) if END.search(blocks[k])), default=None)
            if end is not None and end < last and len(blocks[end + 1].split()) < 4 and blocks[end + 1].strip()[-1:] not in "?!.": end += 1            # the name below the regards
            if end is None and not m[0].rstrip().endswith("!"): end = last - (i < last and blocks[-1].rstrip().endswith("?"))                      # no regards: up to the last question
            letter = 0 if end is None else end - i + 1
        kind = "letter" if letter or QUOTE.search(block) and not (code or fence) else "keep" if code or fence or LEAVE.search(block) or LIST.search(block) else "long" if len(block.split()) > 90 else "say"
        out.append((block, kind))
        letter = max(0, letter - 1)
        if fence % 2: code = not code
    return out


def turns(rows):
    """messages (ts, lang, voice, text, before), oldest first -> what was sent in one go: [(ts, lang, text with one line per message)]. Spoken ones show no typing"""
    out, last = [], None
    for m in rows:
        if m["voice"] or not m["text"].strip(): last = None; continue
        text = m["text"].strip()
        if last and m["lang"] == last["lang"] and m["before"] == last["before"] and 0 <= m["ts"] - last["ts"] <= PAUSE: out[-1] = (out[-1][0], out[-1][1], out[-1][2] + "\n" + text)
        else: out.append((m["ts"], m["lang"], text))
        last = m
    return out


def formal(ask, lang, texts):
    """the same messages in the words of an assistant, "" where the model has changed something that can be counted or changed nothing at a casual message;
    None if its answer was of no use. Somebody who writes proper sentences gets pairs with twice the same: without them the pen would make them sloppier than they are"""
    got = ask(FORMAL.get(lang, FORMAL["en"]), "\n".join(f"{i}. {flat(t.splitlines())}" for i, t in enumerate(texts, 1)), thing("formal", TEXTS), 80 + sum(4 * len(t.split()) + 12 for t in texts), .4)
    got = got.get("formal") if isinstance(got, dict) else None
    if not isinstance(got, list) or len(got) != len(texts): return None
    return [g.strip() if isinstance(g, str) and g.strip() and digits(g) == digits(t) and (g.strip().lower() != t.lower() or PROPER.match(g.strip())) and len(g.split()) <= 8 + 5 * len(t.split()) else "" for g, t in zip(got, texts)]


class Matrix:
    """words x messages, 1 where the word is in the message; only the ones are kept. A match counts the shared words, rare ones more, long messages less"""
    def __init__(self): self.rows, self.at = [], defaultdict(list)
    def add(self, text):
        row = set(words(text))
        for w in row: self.at[w].append(len(self.rows))
        self.rows.append(row)
    def rare(self, w): return math.log(1 + len(self.rows) / (1 + len(self.at.get(w, ()))))
    def match(self, text):
        """{number of the message: how well it fits}"""
        sums = defaultdict(float)
        for w in set(words(text)):
            r = self.rare(w) ** 2
            for i in self.at.get(w, ()): sums[i] += r
        return {i: s / math.sqrt(1 + sum(self.rare(w) ** 2 for w in self.rows[i])) for i, s in sums.items()} if len(sums) < 400 else {i: s / math.sqrt(1 + len(self.rows[i])) for i, s in sums.items()}


class Pen:
    def __init__(self, pairs, lang, ask):
        """pairs: [(formal, the person's messages with one line each)], oldest first · ask(instructions, text, schema, max_tokens, temperature) -> dict or None"""
        self.pairs, self.lang, self.ask = [(f, [x for x in t.splitlines() if x.strip()]) for f, t in pairs], lang if lang in HEAD else "en", ask
        self.matrix, self.long = Matrix(), [len(f.split()) for f, _ in self.pairs]
        for f, _ in self.pairs: self.matrix.add(f)
        self.fixed = self.picture()

    def picture(self):
        """a small picture of everything: evenly over the lengths, the newest of each. Stays the same for a long time, so the model server can keep it"""
        order, out = sorted(range(len(self.pairs)), key=lambda i: self.long[i]), []
        if len(order) < ENOUGH: return out
        for k in range(FIXED): out.append(max(order[int(k / FIXED * len(order)):max(int((k + 1) / FIXED * len(order)), int(k / FIXED * len(order)) + 1)]))
        return sorted(set(out), key=lambda i: (i * 7919) % 1009)

    def found(self, text):
        n, fits = len(text.split()), self.matrix.match(text)
        def worth(i): return fits[i] * math.exp(-4 * math.log((self.long[i] + 2) / (n + 2)) ** 2)
        return sorted((i for i in fits if i not in self.fixed), key=worth, reverse=True)[:FOUND][::-1]            # the best one last, next to the task

    def shown(self, some): a, b = SIDES[self.lang]; return "\n\n".join(f"{a}: {one(self.pairs[i][0])}\n{b}: {flat(self.pairs[i][1])}" for i in some)

    def drafts(self, text):
        n = len(text.split()); k = many(n)
        got = self.ask(HEAD[self.lang] + "\n\n" + self.shown(self.fixed), "\n\n".join(filter(None, (self.shown(self.found(text)), f"{SIDES[self.lang][0]}: {one(text, 1500)}", TASK[self.lang].format(n=k)))), thing("drafts", {"type": "array", "items": TEXTS}), k * (40 + 4 * n), 1.0)
        out = []
        for d in (got.get("drafts") if isinstance(got, dict) else None) or []:
            d = [x.strip() for m in d for x in re.split(r"\n+| / ", m) if x.strip()] if isinstance(d, list) and all(isinstance(m, str) for m in d) else []
            if d and len(d) <= 3 * MOST and d not in out and not twice(d): out.append(d)
        return out

    def same(self, text, draft):
        """does the draft still say it? Asked anew, about this one draft only: looking at several at once it overlooks twice as much"""
        got = self.ask(SAME[self.lang], f"A: {one(text, 1500)}\nB: {flat(draft)}", thing("same", {"type": "boolean"}), 16, 0.0)
        return isinstance(got, dict) and got.get("same") is True

    def shape(self, n):
        """how likely are so many words in so many messages, when an assistant needs n words? Counted in pairs of about that size"""
        def cell(d): return min(9, int(2 * math.log(1 + sum(len(m.split()) for m in d)))), min(4, len(d))
        near = Counter(cell(p) for (_, p), l in zip(self.pairs, self.long) if abs(math.log((l + 2) / (n + 2))) < .25)
        total = sum(near.values())
        return lambda d: (near[cell(d)] + .3) / (total + 10)

    def ranked(self, text, drafts):
        """the best first"""
        likely, there, cut = self.shape(len(text.split())), set(words(text)), [pieces(flat(d)) for d in drafts]
        kept = sum(flat(p) == one(f) for f, p in self.pairs)                                   # how often does this person say it exactly like an assistant?
        kept = math.log((kept + .5) / (len(self.pairs) - kept + .5))
        def worth(i):
            agree = [alike(cut[i], c) for k, c in enumerate(cut) if k != i]
            return AGREE * sum(agree) / max(1, len(agree)) + math.log(likely(drafts[i])) + OWN * len(set(words(flat(drafts[i]))) - there) + (kept if flat(drafts[i]) == one(text, 1500) else 0)
        return [drafts[i] for i in sorted(range(len(drafts)), key=worth, reverse=True)]

    def best(self, text, drafts):
        good = [d for d in self.ranked(text, drafts) if not guard.changed(text, "\n".join(d), self.lang)]
        return next((d for d in good[:TRIES] if self.same(text, d)), None)

    def say(self, text, plain=None):
        """-> the messages to send, or None. If no draft is good, once more: a longer text in two halves, and a half that fails again stays in the agent's words"""
        start, drafts = time.monotonic(), self.drafts(text)
        new = self.best(text, drafts) if drafts else None
        if new or not drafts or time.monotonic() - start > PATIENCE: return few(new) if new else None
        parts = halves(text)
        new = [self.best(p, self.drafts(p)) for p in parts]
        return few([m for p, s in zip(parts, new) for m in (s or [plain(p) if plain else p])]) if any(new) else None

    def reply(self, reply, plain=None):
        """a whole reply -> the messages to send, or None if it stays as it is. Lists, tables, code and long passages stay; then only what stands before and after them is said again.
        `plain` gives the person's look to the passages the pen leaves alone"""
        if len(self.pairs) < ENOUGH or not reply.strip() or len(reply) > 12000: return None
        parts = paragraphs(reply)
        free = [i for i, (_, kind) in enumerate(parts) if kind == "say"]
        if len(free) == len(parts) and len(reply.split()) <= 120: return self.say(reply, plain)
        new = {i: s for i in {*free[:1], *free[-1:]} if (s := self.say(parts[i][0], plain))}
        return ["\n\n".join("\n".join(new[i]) if i in new else plain(t) if plain and kind in ("say", "long") else t for i, (t, kind) in enumerate(parts))] if new else None
