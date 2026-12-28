"""WHAT NEEDS A MODEL, and only when the chat is quiet: about five short calls a day.

Learning itself needs none. Voice (voice.py), moves (moves.py), habits (habits.py) and moments (moments.py) are counted message by message. The model only
  1 sorts     favourite expressions, each one once: a manner of speaking ("you feel me") may appear in answers, a way of asking ("can you") may not
  2 guesses   what the person wrote in moments it hasn't been shown, so that the counts can say how much the twin sounds like them
  3 foresees  what they will bring up next. The predictions are sealed; later messages open them. What came true counts."""
import random
import re
import time

from . import habits, look, own, wording

LEAST, TEST = 8, 8                  # new messages before it is worth it · moments per test
ENVELOPE, OPEN = 5, 45              # predictions per day · days until a prediction that didn't come true is opened anyway


def tongue(lang):
    """how a prompt names the language; for the less tested ones the messages themselves decide (a Dane is taken for a Swede)"""
    return own.NAMES[lang] if lang in ("en", "de") else "the language of the messages" + (f", probably {own.NAMES[lang]}" if lang in own.NAMES else "")


OTHER = """Below are moments from chats between different people and their assistant: how the assistant's last message went.
For each one write what an average user would most likely send next: one ordinary chat message in %s.
People are brief and practical with an assistant; they rarely thank it, they mostly go on with the next question, wish or decision.
JSON: {"next": ["...", ...]} with exactly %d entries in the same order."""
GUESS = """You are the digital twin of one particular person and imitate them so well that nobody could tell the difference.
Below: what is known about them, real messages of theirs, then moments from their chat with an assistant (how the assistant's last message ended).
For each moment write the one message this person sent next: their intention, their decision, their attitude, their length, their words, in %s.
JSON: {"next": ["...", ...]} with exactly %d entries in the same order."""
WORDS = """Below are expressions one person likes to use in messages to their assistant, each with examples. Now this same person ANSWERS somebody's questions: about the weather, trains, medicine, a broken printer.
Which of the expressions can they go on using there as a mere manner of speaking, so that the answer says exactly the same with them and without them? Fillers, openings and closings, tags, slang, intensifiers, exaggerations, favourite connecting words.
Not among them: ways to ask, request or order something ("can you", "how to", "give me"), words that say who does, did or wants something ("did you", "i want"), names of things and their abbreviations, words of a topic or a task, conditions, negations, points in time.
JSON: {"manner": [numbers]}"""
NEXT = """These are messages one particular person sent to their AI assistant. Come up with %d NEW messages in %s that this same person will send in the coming weeks: things they have not asked or said yet, but that follow from what occupies them and how they think.
First "because": what in their messages leads there, in at most ten words (the next step of something they began, something that would annoy or amuse them, a question they ask about everything). Then "message": the message itself, one sentence, the way they would type it.
Each one about something else and with a content of its own, concrete enough that one could check later whether it came true, and clear to somebody who doesn't know the messages below. Never glue old sentences together, and use at most one of their typical expressions in each.%s
JSON: {"next": [{"because": "...", "message": "..."}, ...]}"""
MET = """Below are predictions of what a person would bring up, and then messages they really sent afterwards. Which predictions came true? The message has to have the same subject and essentially the same wish; details may differ. Be strict.
JSON: {"met": [{"prediction": 1, "message": 5}, ...]}, empty if none did."""
ASKED = """You are the digital twin of one particular person. Somebody wants to know what this person would say, think or decide. Below: what is known about how they think, counted in their messages and compared with other people, and real messages of theirs (in brackets: what was said to them before).
Answer as the person, in the first person, the way they would in a chat: their verdict, their reasons, their manner and their words, at most 80 words, in %s. Let what is known about them decide, not your own opinion and not what most people would say.
The messages show how they think and talk: never repeat their sentences, or details that have nothing to do with the question. Don't invent experiences, events or facts of their life. "messages": the numbers of the messages your answer rests on, at most three; empty if none fits and you had to guess.
JSON: {"answer": "...", "messages": [..]}"""

NUMBERS, TEXT = {"type": "array", "items": {"type": "integer"}}, {"type": "string"}
def thing(**k): return {"type": "object", "properties": k, "required": list(k)}


NEXTS, MANNER, SAID = thing(next={"type": "array", "items": TEXT}), thing(manner=NUMBERS), thing(answer=TEXT, messages=NUMBERS)
IDEAS = thing(next={"type": "array", "items": thing(because=TEXT, message=TEXT)})
MEETINGS = thing(met={"type": "array", "items": thing(prediction={"type": "integer"}, message={"type": "integer"})})


class Interrupted(Exception): """the person is writing: stop here, the next quiet moment goes on"""


def one_line(t): return re.sub(r"\s*\n\s*", " / ", (t or "").strip())
def situation(m, n=300): return re.sub(r"\s+", " ", m["before"] or "").strip()[-n:]
def shown(text, before="", n=110): return (f"[… {before.strip()[-n:]}] " if before.strip() else "") + one_line(text)[:320]
def numbered(items): return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))
def items(got, key): return got[key] if isinstance(got.get(key), list) else []
def numbers(got, key, of): return [of[n - 1] for n in items(got, key) if isinstance(n, int) and 1 <= n <= len(of)]


def fresh(ideas, texts):
    """without those that are glued together from old messages: more than half of their runs of three words are known"""
    def runs(t): w = wording.WORD.findall(t.lower()); return set(zip(w, w[1:], w[2:]))
    said = set().union(*map(runs, texts))
    return [x for x in ideas if len(runs(x) & said) <= .5 * len(runs(x))]


class Learner:
    def __init__(self, store, ask, mind, go_on=lambda: True, clock=time.time):
        """ask(instructions, text, schema, max_tokens) -> dict or None · mind(who, lang) -> what is counted (engine.Mind) · go_on() -> may it use the model now?"""
        self.store, self._ask, self.mind, self.go_on, self.clock = store, ask, mind, go_on, clock

    def ask(self, *a):
        if not self.go_on(): raise Interrupted
        got = self._ask(*a)
        return got if isinstance(got, dict) else {}

    def due(self, who): return len(self.store.fresh(who, LEAST)) >= LEAST

    def round(self, who):
        """everything that is waiting, in one go -> what happened, or None if there is too little"""
        new = self.store.fresh(who)
        if len(new) < LEAST: return None
        for lang in {m["lang"] for m in new}: self.sort(who, lang)
        likeness, met = self.test(who, new), self.open(who, new)
        self.seal(who)
        number = self.store.do("insert into round(who,ts,day,n,likeness) values(?,?,?,?,?)", who, self.clock(), time.strftime("%Y-%m-%d", time.localtime(self.clock())), len(new), likeness)
        self.store.do(f"update said set round=? where who=? and round=0 and id<={max(m['id'] for m in new)}", number, who)
        return {"n": len(new), "likeness": likeness, "met": met}

    # 1 sorting -----------------------------------------------------------------------------------------------------------------------
    def sort(self, who, lang):
        """Which of their favourite expressions may turn up in answers? Asked once per expression."""
        mind, known = self.mind(who, lang), self.store.get(who, f"manner {lang}", {})
        rows = mind.rows()
        if not mind.voice.crowd or len(rows) < 20: return
        texts = [t for t, _ in reversed(rows)]
        todo = [x for x, _ in habits.expressions(mind.voice, rows) if x not in known]
        if not todo: return
        def shown_as(x):
            one = wording.usage(x, texts) or x
            return " / ".join(filter(None, (one, wording.usage(x, [t for t in texts if one not in t]))))
        got = self.ask(WORDS, numbered(f"{x}   (examples: {shown_as(x)})" for x in todo), MANNER, 300).get("manner")
        if isinstance(got, list): self.store.set(who, f"manner {lang}", {**known, **{x: i in got for i, x in enumerate(todo, 1)}})

    def manner(self, who, lang): return [x for x, yes in self.store.get(who, f"manner {lang}", {}).items() if yes]

    # 2 guessing ----------------------------------------------------------------------------------------------------------------------
    def test(self, who, new):
        """How much like the person does the twin sound in moments it hasn't seen? 0 = like a typical user, 1 = like the person's own messages. Heard by the counts, without the messages in question."""
        ready = [m for m in new if situation(m) and len(look.words(m["text"])) > 2]
        lang = max({m["lang"] for m in ready}, key=lambda x: sum(m["lang"] == x for m in ready), default="")
        some, mind = [m for m in ready if m["lang"] == lang][-TEST:], self.mind(who, lang)
        if len(some) < 5 or not mind.voice.crowd or mind.voice.n < 40: return None
        moments = "Moments:\n" + numbered(f"[… {situation(m)}]" for m in some)
        hidden, past = {m["text"] for m in some}, []
        for m in some: past += [x for x in mind.moments.find(situation(m), 4, fits=lambda t: t not in hidden) if x not in past]
        known = mind.known("en") + "\n\nReal messages of theirs:\n" + "\n".join("» " + shown(t, b, 90) for t, b, *_ in past) + "\n\n"
        for column, prompt, text in (("other", OTHER, moments), ("guess", GUESS, known + moments)):
            got = items(self.ask(prompt % (tongue(lang), len(some)), text, NEXTS, 2000), "next")
            if len(got) != len(some): return None
            for m, x in zip(some, got):
                m[column] = re.sub(r"^(?:\d+\.\s*)?(?:\[….*?\]\s*)?", "", str(x or "")).replace(" / ", "\n").strip()
                if lang and own.language(m[column]) not in ("", lang): m[column] = ""            # wrong language: no use
                self.store.do(f"update said set {column}=? where id=?", m[column], m["id"])
        some = [m for m in some if m["other"] and m["guess"]]
        if len(some) < 5: return None
        def sounds(key): return sum(m["heard"] if key == "text" and m["heard"] is not None else mind.voice.hears(m[key]) for m in some) / len(some)
        real, twin, other = map(sounds, ("text", "guess", "other"))
        return (twin - other) / (real - other) if real - other > .5 else None

    # 3 foresight ---------------------------------------------------------------------------------------------------------------------
    def imagine(self, who, lang, count=ENVELOPE, about=""):
        """messages the person has never sent but could: subjects of theirs x habits of theirs that have never met, and how they think"""
        mind = self.mind(who, lang)
        rows = mind.rows()
        if len(rows) < 30: return []
        texts = [t for t, _ in rows]
        some = [t for t, *_ in mind.moments.find(about, 14)] if about else random.Random(len(rows)).sample(texts[-400:], min(20, len(texts)))
        text = "Messages:\n" + "\n".join("- " + one_line(t)[:220] for t in some) + "\n\n" + mind.known("en")
        if len(rows) >= 100 and (pairs := habits.unmet(mind.voice, rows, manner=self.manner(who, lang))): text += "\n\nSubjects and habits of theirs that have never met. Use one where a natural wish comes out of it: " + "; ".join(f'"{s}" with "{f}"' for s, f, *_ in pairs)
        topic = f' All of them about this: "{about[:200]}".' if about else ""
        got = [re.sub(r"\s+", " ", str(x.get("message") or "")).strip() for x in items(self.ask(NEXT % (count + 3, tongue(lang), topic), text, IDEAS, 110 * (count + 3)), "next") if isinstance(x, dict)]
        return fresh([x for x in dict.fromkeys(got) if 8 < len(x) < 400], texts)[:count]

    def seal(self, who):
        """once a day"""
        day = time.strftime("%Y-%m-%d", time.localtime(self.clock()))
        if self.store.get(who, "sealed", "") >= day: return
        for x in self.imagine(who, self.store.get(who, "lang", "") or "en"): self.store.do("insert into idea(who,ts,text) values(?,?,?)", who, self.clock(), x)
        self.store.set(who, "sealed", day)

    def open(self, who, new):
        """did one of the sealed predictions come true?"""
        self.store.do("update idea set state='missed' where who=? and state='sealed' and ts<?", who, self.clock() - OPEN * 86400)
        waiting, out = self.store.rows("select * from idea where who=? and state='sealed' order by id desc limit 80", who), []
        new = [m for m in new if waiting and m["ts"] > waiting[-1]["ts"]][-40:]
        if not new: return out
        for g in items(self.ask(MET, "Predictions:\n" + numbered(i["text"] for i in waiting) + "\n\nMessages:\n" + numbered(one_line(m["text"])[:260] for m in new), MEETINGS, 300), "met"):
            p, m = (g.get("prediction"), g.get("message")) if isinstance(g, dict) else (None, None)
            if isinstance(p, int) and isinstance(m, int) and 1 <= p <= len(waiting) and 1 <= m <= len(new) and new[m - 1]["ts"] > waiting[p - 1]["ts"] and waiting[p - 1]["text"] not in out:
                self.store.do("update idea set state='met', met=?, met_at=? where id=?", new[m - 1]["text"], new[m - 1]["ts"], waiting[p - 1]["id"]); out.append(waiting[p - 1]["text"])
        return out

    # /twin ask -----------------------------------------------------------------------------------------------------------------------
    def speak(self, who, lang, question):
        """what would they say? -> (answer, the real messages it rests on [(text, time)]) or None"""
        mind = self.mind(who, lang)
        found = mind.moments.find(question, 16)[::-1]
        got = self.ask(ASKED % tongue(lang), mind.known("en") + "\n\nMessages:\n" + numbered(shown(t, b) for t, b, *_ in found) + f"\n\nThe question: {question[:600]}", SAID, 500)
        if not str(got.get("answer") or "").strip(): return None
        ids = [f[3] for f in numbers(got, "messages", found)][:3]
        return str(got["answer"]).strip(), [(m["text"], m["ts"]) for i in ids for m in self.store.rows("select text, ts from said where id=?", i)]
