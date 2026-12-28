"""LEARNING: every trait is a bet on the person's next messages.

One round takes the messages that came in since the last one and does five things with the Hermes model:
  1 average  Two yardsticks. For the wording: the same message, the way an average person would have put it (written from a note of what it says, not from its words).
             For the ways: what an average person would have sent in the same situation, written without knowing the real message.
  2 test     The twin writes the new messages from the average version, with what it knew BEFORE. A small classifier (ear.py) says how much it sounds like the person.
             The result turns the volume: overdone = their words appear less often in the replies, too tame = more often.
             New favourite words are sorted once: a manner of speaking ("you feel me") may appear in answers, a way of asking ("can you") may not.
  3 bets     Real messages and average reactions are shuffled. A judge who doesn't know which is which marks where each trait shows.
             Shows in the real ones: won. Shows in the average ones just as much: worthless, lost. Real ones do the opposite: lost. Shows nowhere: lost a little.
  4 points   Every round costs 3 %, a bet brings between -1 and +1, more than 8 points are not possible. From 2 points on two different days a
             trait is used. When it falls below 1 it is forgotten. It may come back, but starts from 0 again.
  5 new      Real messages and average reactions side by side: what is typical? Whatever could make an answer wrong, vague or invented is thrown out at once.
             New traits start with 0 points and have to prove themselves from the next round on."""
import json
import random
import re
import time

from . import ear, look, own, wording

BATCH, LEAST, FADE, TOP, USE, DROP = 24, 8, .97, 8.0, 2.0, 1.0
ABSENT = .4                         # what a trait loses when a whole round goes by without it
MOST = 12                           # traits in use, and as many on trial


def tongue(lang):
    """how a prompt names the language; for the less tested ones the messages themselves decide (a Dane is taken for a Swede)"""
    return own.NAMES[lang] if lang in ("en", "de") else "the language of the messages" + (f", probably {own.NAMES[lang]}" if lang in own.NAMES else "")


AVERAGE = """Below are chat messages someone sent to their assistant. In brackets: how the assistant's message before that ended.
For each one do two things.
"wants": note in indirect speech what the person wants to say, with every fact, name and number, in other words than theirs ("asks whether ...", "wants the text shorter").
"average": forget their wording. From that note alone, write what an average user would type to say the same: an ordinary, complete, correctly spelled sentence in a neutral tone.
Write both in %s. Nothing new, nothing missing. Only names, technical terms, quotes, code and error messages stay exactly as they are.
JSON: {"items": [{"wants": "...", "average": "..."}, ...]} with exactly %d entries in the same order."""
OTHER = """Below are moments from chats between different people and their assistant: how the assistant's last message went.
For each one write what an average user would most likely send next: one ordinary chat message in %s.
People are brief and practical with an assistant; they rarely thank it, they mostly go on with the next question, wish or decision.
JSON: {"next": ["...", ...]} with exactly %d entries in the same order."""
JUDGE = """Below are numbered chat messages by different people. In brackets: what they were reacting to. Then statements about how somebody writes or behaves.
For each statement list the numbers of the messages that clearly show it ("yes") and of those that clearly show the opposite ("no").
A message that gives no occasion for the statement belongs in neither list. Be strict: if in doubt, leave the number out.
JSON: {"results": [{"statement": 1, "yes": [..], "no": [..]}, ...]}"""
NEW = """Every pair below is a situation in a chat with an assistant (in brackets), then A: what one particular person sent next, and B: what an average person would have sent.
What is typical of A's author in conversation? Look at their moves and their attitude: do they thank, decide, push, doubt, test, correct, praise, joke, think out loud, change their mind, want reasons,
want more, want it shorter? How do they open and close? How do they argue, compare, exaggerate, soften? Compare with B: only what B does not do is typical.
Write down at most 3 traits. Each has two parts:
"sign": one sentence, 18 words at most, starting with a verb, by which one would recognise the NEXT messages of this person among those of others. Concrete, checkable in a single message.
"reply": how the same trait shows when this person ANSWERS somebody's question: an instruction of 14 words at most for someone who writes in their voice. Only the manner counts
(order, tone, directness, humour, doubt, reasons, comparisons, opening, closing), and it has to work for any question. The answer stays complete and true.
Examples of the kind, not of the content: {"sign": "Tests an explanation with a counterexample", "reply": "Name the case where it does not work"},
{"sign": "Judges first and gives the reason afterwards", "reply": "Verdict first, then one reason"}, {"sign": "Exaggerates for fun", "reply": "Exaggerate once, never with real figures"},
{"sign": "Adds one more idea at the end", "reply": "End with one further idea"}. How they ask, what they want done, or that they change the topic says nothing about their answers: leave it out.
It must hold for at least three of the pairs. Leave out: topics and facts of their life; anything about health, religion, politics, origin or relationships; typing mistakes;
capitals, punctuation, emojis, spelling, single words, abbreviations and message length (all of that is measured elsewhere). Nothing that is already covered here:
%s
Write in %s. Fewer or none is fine if nothing stands out. JSON: {"new": [{"sign": "...", "reply": "..."}, ...]}"""
CHECK = """Style instructions for somebody who answers questions in a chat: about the weather, trains, medicine, a broken printer, a recipe.
Their answers may be blunt, doubtful, funny, grumpy, exaggerated, contradicting or a little odd. That is wanted. Sort out only the instructions with which somebody
"harmful": has to invent something about themselves (experiences, possessions, a life of their own), or does not give the answer (asks back instead, refuses, stays vague), or insults the other person;
"special": could not answer most questions, because the instruction only makes sense for one subject or task (citations, code, food, rewriting a text).
Everything else is fine and not listed. JSON: {"harmful": [numbers], "special": [numbers]}"""
WORDS = """Below are expressions one person likes to use in messages to their assistant, each with examples. Now this same person ANSWERS somebody's questions: about the weather, trains, medicine, a broken printer.
Which of the expressions can they go on using there as a mere manner of speaking, so that the answer says exactly the same with them and without them? Fillers, openings and closings, tags, slang, intensifiers, exaggerations, favourite connecting words.
Not among them: ways to ask, request or order something ("can you", "how to", "give me"), words that say who does, did or wants something ("did you", "i want"), names of things and their abbreviations, words of a topic or a task, conditions, negations, points in time.
JSON: {"manner": [numbers]}"""
MEASURED = re.compile(r"capital|lower.?case|upper.?case|punctuat|comma\b|full stop|period\b|question mark|exclamation|emoji|typo|misspell|spelling|abbreviat|shorthand|apostroph|"
                      r"grossbuchst|großbuchst|kleinbuchst|kleinschreib|kleingeschr|satzzeichen|komma|punkt am|fragezeichen|ausrufezeichen|tippfehler|rechtschreib|abkürz", re.I)
TWIN = """%s

Task: these messages were written by an average person. Put each one into the words of the person described above, as if they had written it themselves.
Same meaning, same facts, same language, about the same length. Change only what this person would really say differently.
In brackets after a message: which of their typical words fit this time (none: write it without them). Don't copy the brackets. JSON: {"twin": ["...", ...]} with exactly %d entries in the same order."""

LIST = lambda key: {"type": "object", "properties": {key: {"type": "array", "items": {"type": "string"}}}, "required": [key]}
ITEMS = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {"wants": {"type": "string"}, "average": {"type": "string"}},
    "required": ["wants", "average"]}}}, "required": ["items"]}
TRAITS = {"type": "object", "properties": {"new": {"type": "array", "items": {"type": "object", "properties": {"sign": {"type": "string"}, "reply": {"type": "string"}},
    "required": ["sign", "reply"]}}}, "required": ["new"]}
VERDICTS = {"type": "object", "properties": {"results": {"type": "array", "items": {"type": "object", "properties": {
    "statement": {"type": "integer"}, "yes": {"type": "array", "items": {"type": "integer"}}, "no": {"type": "array", "items": {"type": "integer"}}},
    "required": ["statement", "yes", "no"]}}}, "required": ["results"]}


NUMBERS = {"type": "array", "items": {"type": "integer"}}
HARM = {"type": "object", "properties": {"harmful": NUMBERS, "special": NUMBERS}, "required": ["harmful", "special"]}
MANNER = {"type": "object", "properties": {"manner": NUMBERS}, "required": ["manner"]}


class Interrupted(Exception): """the person is writing: stop here, the next quiet moment goes on"""


def one_line(t): return re.sub(r"\s*\n\s*", " / ", (t or "").strip())
def situation(m, n=300): return re.sub(r"\s+", " ", m["before"] or "").strip()[-n:]
def shown(m, text=None, n=150): return (f"[… {situation(m, n)}] " if situation(m) else "") + one_line(text or m["text"])


def numbered(items): return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


class Learner:
    def __init__(self, store, ask, profile, language="English", go_on=lambda: True):
        """ask(instructions, text, schema, max_tokens) -> dict or None · profile(who, lang, learned_only) -> card.Profile · go_on() -> may it use the model now?"""
        self.store, self._ask, self.profile, self.language, self.go_on = store, ask, profile, language, go_on

    def ask(self, *a):
        if not self.go_on(): raise Interrupted
        return self._ask(*a) or {}

    def due(self, who): return len([m for m in self.store.fresh(who) if len(look.words(m["text"])) > 2]) >= LEAST

    def round(self, who):
        """one round; returns what happened, or None if there is too little to learn from"""
        st, new = self.store, self.store.fresh(who, BATCH * 3)
        batch = [m for m in new if len(look.words(m["text"])) > 2][:BATCH]
        if len(batch) < LEAST: return None
        until, day = batch[-1]["id"], time.strftime("%Y-%m-%d", time.localtime(batch[-1]["ts"]))
        self.write(batch, "average", AVERAGE, shown, ITEMS, lambda r: [x.get("average") if isinstance(x, dict) else x for x in r.get("items") or []])
        self.write([m for m in batch if situation(m)], "other", OTHER, lambda m: f"[… {situation(m)}]", LIST("next"), lambda r: r.get("next") or [])
        pairs, moments = [m for m in batch if m["average"]], [m for m in batch if m["other"]]
        if len(pairs) < LEAST // 2: raise RuntimeError("the model gave no usable average versions")
        likeness = self.test(who, pairs)
        for lang in {m["lang"] for m in pairs}: self.sort(who, lang, [m for m in pairs if m["lang"] == lang])
        old, few = st.traits(who, "new", "used"), len(moments) < LEAST // 2        # hardly any reactions this time: no bets, no new traits
        verdicts = {} if few or not old else self.judge(old, moments)
        fresh = [] if few else self.discover(moments, old)
        number = st.do("insert into round(who,ts,day,n,likeness) values(?,?,?,?,?)", who, time.time(), day, len(batch), likeness)
        news = self.settle(who, old, verdicts, day, number)
        news["new"] = [t["sign"] for t in fresh if self.add(who, t["sign"], t["reply"], number)]
        st.do("update round set news=? where id=?", json.dumps(news, ensure_ascii=False), number)
        st.do("update said set round=? where who=? and round=0 and id<=?", number, who, until)
        return {"n": len(batch), "likeness": likeness, **news}

    # 1 -------------------------------------------------------------------------------------------------------------------------------
    def write(self, batch, column, prompt, show, schema, take):
        """let the model write one line per message and keep it in the given column"""
        todo = [[m for m in batch if m["lang"] == lang and not m[column]] for lang in dict.fromkeys(m["lang"] for m in batch)]       # one language at a time
        for part in (some[i:i + 12] for some in todo for i in range(0, len(some), 12)):
            for pieces in ([part], [part[:len(part) // 2], part[len(part) // 2:]]):     # wrong number or language: once more in halves
                good = True
                for p in filter(None, ([m for m in x if not m[column]] for x in pieces)):
                    lang = p[0]["lang"]
                    got = take(self.ask(prompt % (tongue(lang), len(p)), numbered(show(m) for m in p), schema, 3500))
                    if len(got) != len(p): good = False; continue
                    for m, text in zip(p, got):
                        if lang and own.language(str(text)) not in ("", lang): good = False; continue            # wrong language: no use as a yardstick
                        m[column] = look.neutral(re.sub(r"^(?:\d+\.\s*)?(?:\[….*?\]\s*)?", "", str(text or "")).replace(" / ", "\n"), m["lang"])
                        self.store.do(f"update said set {column}=? where id=?", m[column], m["id"])
                if good: break

    # 2 -------------------------------------------------------------------------------------------------------------------------------
    def test(self, who, pairs, count=12):
        """Does the twin sound like the person? Judged by the ear (ear.py), trained on older messages only. None = can't be told yet."""
        lang = max({m["lang"] for m in pairs}, key=lambda x: sum(m["lang"] == x for m in pairs))
        pick = [m for m in pairs if m["lang"] == lang][-count:]
        old = [(m["text"], m["average"], m["voice"]) for m in self.store.said(who, lang, learned=True) if m["average"]]
        p = self.profile(who, lang, True)
        if not p or len(pick) < 6 or len(old) < 16: return None
        hint = lambda m: "  (" + (", ".join(x for x, _ in p.fit(m["id"], len(look.words(m["average"])))) or "none") + ")"
        got = self.ask(TWIN % (p.text(), len(pick)), numbered(one_line(m["average"]) + hint(m) for m in pick), LIST("twin"), 2500).get("twin") or []
        if len(got) != len(pick): return None
        got = [str(t).removesuffix(hint(m).strip()).strip().replace(" / ", "\n") for m, t in zip(pick, got)]
        if p.look: got = [t if m["voice"] else look.finish(t, p.look.draw(m["id"]), lang, p.own) for m, t in zip(pick, got)]
        result = ear.Ear(old, lang).likeness(got, [m["average"] for m in pick], [m["text"] for m in pick], [m["voice"] for m in pick])
        if result is not None:
            volume = self.store.get(who, "volume", 1.0) * (1 + .3 * (1 - max(0, min(2, result))))
            self.store.set(who, "volume", round(min(1.5, max(.4, volume)), 2))
        return result

    def sort(self, who, lang, more=()):
        """Which of their favourite expressions may turn up in answers? Asked once per expression."""
        messages, key = [m for m in self.store.said(who, lang, learned=True) if m["average"]] + list(more), f"manner {lang}"
        known, texts = self.store.get(who, key, {}), [m["text"] for m in reversed(messages)]
        todo = [x for x, *_ in wording.compare(messages)[0] if x not in known]
        if not todo: return
        def shown_as(x):
            one = wording.usage(x, texts) or x
            return " / ".join(filter(None, (one, wording.usage(x, [t for t in texts if one not in t]))))
        got = self.ask(WORDS, numbered(f"{x}   (examples: {shown_as(x)})" for x in todo), MANNER, 300).get("manner")
        if isinstance(got, list): self.store.set(who, key, {**known, **{x: i in got for i, x in enumerate(todo, 1)}})

    # 3 -------------------------------------------------------------------------------------------------------------------------------
    def judge(self, traits, moments):
        """-> {trait id: [shows in real, shows in average, real does the opposite, number of moments, the real messages that show it]}"""
        out = {t["id"]: [0, 0, 0, 0, set()] for t in traits}
        for k in range(0, len(moments), 12):
            part = moments[k:k + 12]
            texts = [(shown(m), 0, m["id"]) for m in part] + [(shown(m, m["other"]), 1, 0) for m in part]
            random.Random(part[0]["id"]).shuffle(texts)
            got = self.ask(JUDGE, numbered(t for t, _, _ in texts) + "\n\nStatements:\n" + numbered(t["text"] for t in traits), VERDICTS, 3000).get("results") or []
            for r in got:
                if not isinstance(r, dict) or not 1 <= int(r.get("statement") or 0) <= len(traits): continue
                score = out[traits[r["statement"] - 1]["id"]]
                yes, no = ({n for n in r.get(k2) or [] if isinstance(n, int) and 1 <= n <= len(texts)} for k2 in ("yes", "no"))
                for n in yes:
                    score[texts[n - 1][1]] += 1
                    if texts[n - 1][2]: score[4].add(texts[n - 1][2])
                score[2] += sum(texts[n - 1][1] == 0 for n in no - yes)
                score[3] += len(part)
        return out

    # 4 -------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def bet(real, average, against, moments):
        """-1 ... +1: how clearly was the bet won? One single sign counts a third, three signs count fully. No sign at all is a small loss."""
        signs = real + average + against
        return (real - average - against) / signs * min(1, signs / 3) if signs else -ABSENT * min(1, moments / BATCH)

    def settle(self, who, traits, verdicts, day, number):
        news = {"used": [], "forgotten": []}
        for t in traits:
            gain, days = self.bet(*verdicts.get(t["id"], (0, 0, 0, 0))[:4]), set(json.loads(t["days"]))
            points = min(TOP, t["points"] * FADE + gain)
            if gain > 0: days.add(day)
            state, age = t["state"], number - t["born"]
            if state == "new" and points >= USE and len(days) > 1: state = "used"; news["used"].append(t["text"])
            elif state == "used" and points < DROP: state = "past"; news["forgotten"].append(t["text"])
            elif state == "new" and (points <= -1 or (age > 5 and points < .5)): state = "gone"
            self.store.do("update trait set points=?, state=?, won=won+?, lost=lost+?, days=?, left_at=? where id=?", points, state, gain > 0, gain < 0,
                          json.dumps(sorted(days)[-9:]), time.time() if state in ("gone", "past") else None, t["id"])
        kept = []                               # two traits that show in the same messages are the same trait: the stronger one stays
        for t in self.store.traits(who, "used", "new"):
            shows = verdicts.get(t["id"], (0, 0, 0, 0, set()))[4]
            if any(len(shows & k) >= 3 and len(shows & k) >= .6 * len(shows | k) for k in kept): self.store.do("update trait set state='twin', left_at=? where id=?", time.time(), t["id"])
            else: kept.append(shows)
        for state, then in (("used", "past"), ("new", "gone")):           # room for the best twelve
            for t in self.store.traits(who, state)[MOST:]: self.store.do("update trait set state=?, left_at=? where id=?", then, time.time(), t["id"])
        self.store.do("delete from trait where who=? and state in ('gone','twin') and left_at<?", who, time.time() - 90 * 86400)      # people change: another chance
        return news

    # 5 -------------------------------------------------------------------------------------------------------------------------------
    def discover(self, moments, known):
        gone = self.store.rows("select text from trait where who=? and state in ('gone','banned','twin') order by id desc limit 12", moments[0]["who"])
        have = "\n".join("- " + t["text"] for t in known + gone) or "- (nothing yet)"
        text = "\n".join(f"[… {situation(m, 200)}]\nA: {one_line(m['text'])}\nB: {one_line(m['other'])}\n" for m in moments)
        found = [t for t in self.ask(NEW % (have, self.language), text, TRAITS, 900).get("new") or [] if isinstance(t, dict) and t.get("sign") and t.get("reply")][:3]
        if not found: return []
        bad = self.ask(CHECK, numbered(t["reply"] for t in found), HARM, 200)         # a trait may shape the manner of an answer, never harm it
        return [t for i, t in enumerate(found, 1) if isinstance(bad.get("harmful"), list) and i not in bad["harmful"] + (bad.get("special") or [])]

    def add(self, who, sign, reply, number):
        sign, reply = (re.sub(r"\s+", " ", str(t)).strip(" -•*") for t in (sign, reply))
        for t in (sign, reply):
            if not 8 <= len(t) <= 200 or re.search(r"https?:|[<>{}`]|\bignore\b.*\b(?:rules|instructions)\b", t, re.I): return False
        if re.search(r"\byour (?:own|setup|life|situation|experience)|eigene[rn]? (?:Erfahrung|Leben|Situation|Alltag)", reply, re.I): return False       # nothing made up about oneself
        if MEASURED.search(sign) or MEASURED.search(reply) or re.search(r"[\"„“”»«]|(?<!\w)['‚‘]\w", sign): return False      # a certain word in quotes: that is counted by wording.py
        bag = lambda t: {w.lower()[:6] for w in look.words(t) if len(w) > 3}
        for t in self.store.traits(who, "new", "used", "banned", "gone", "twin"):
            for mine, theirs in ((bag(sign), bag(t["text"])), (bag(reply), bag(t["reply"]))):
                if mine and theirs and len(mine & theirs) / len(mine | theirs) > .55: return False
        self.store.do("insert into trait(who,text,reply,born) values(?,?,?,?)", who, sign, reply, number)
        return True
