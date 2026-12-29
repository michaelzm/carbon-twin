"""The engine: reads along, counts every message the moment it arrives, loads what fits before every reply, gives the reply its look, and thinks about
the person when the chat is quiet. It knows nothing about Hermes; __init__.py connects the two."""
import contextvars
import json
import logging
import re
import threading
import time
from collections import OrderedDict
from pathlib import Path

from . import card, chats, habits, look, own, pen
from .learn import Interrupted, Learner
from .mind import HABIT, Mind, times
from .moves import MOVES
from .store import Store, person

log = logging.getLogger("carbon-twin")
AGAIN = 10                          # the whole card again after so many replies, in between only the moments that fit
FITTING = 8                         # moments per reply
PAIRS, BATCH = 3000, 8              # pairs per language the pen looks things up in · made in one call
SAY = {
"en": {
 "state": {"full": "on", "light": "on, light (only wording and manner, capitals and end marks stay normal)", "off": "off (it keeps learning)"}, "title": "Carbon Twin: {s}",
 "alike": "Likeness: {a} % (0 % = a typical user, 100 % = your own messages; test rounds: {n}).",
 "from": "Counted: {n} messages.", "empty": "Nothing learned yet. I read along; after about 20 messages I start to know you, and every further one sharpens the picture.",
 "react": "Short reactions: ", "look": "Look: ", "words": "Words: ", "without": "You hardly ever say: ", "world": "Your world: ", "ways": "How you think, compared with {m} other people:", "less": "Rarely: ",
 "think": ("Thinking before rewording: off, so replies come as fast as possible. /twin think on switches it on.", "Thinking before rewording: on, a little. Replies take somewhat longer. /twin think off switches it off."),
 "help": "/twin ask … · ideas · why · off · light · full · think on · forget 2 · learn · import · card · delete", "on": "Done. From the next reply on: {s}.", "gone": "Forgotten, and I will not learn it again: ", "which": "What exactly? For example /twin forget 2 (a way) or /twin forget kinda (a word).",
 "busy": "I am already learning.", "learning": "I will learn as soon as the chat has been quiet for a moment. /twin shows the result.", "few": "Too little new material: {n} of 8 messages.",
 "ask": "What should I answer as you? For example: /twin ask would I buy a used e-bike?", "because": "Built on:", "guess": "I have found nothing of yours about this, so take it as a guess.", "none": "The model gave no usable answer. Please try again.",
 "ideas": "You haven't said any of this yet, but you could have:", "few_ideas": "For ideas of yours I need to know you better: about 30 messages.", "used": "For my last reply I looked at these messages of yours:", "unused": "For my last reply I looked up nothing.",
 "ear": "Ear: among ten messages, nine of them from strangers, I find yours in {p} % of cases, before I have learned from it (at the beginning {q} %, by chance 10 %).", "met": "Foresight: {a} of {b} sealed predictions came true. The last one: \"{x}\"", "sealed": "Foresight: {n} predictions about what you will bring up are sealed.",
 "sure": "This deletes everything I know about you. If you are sure: /twin delete yes", "deleted": "Everything deleted. I start again from zero.", "nocard": "There is no card yet.",
 "head": "Head start: /twin import learns from your older chats, /twin import whatsapp from chats you have exported.",
 "pen": "Pen: {n} of your messages to write from.", "pen_soon": "Pen: starts at {m} of your messages, {n} are ready. Faster with /twin import whatsapp.", "pen_wait": " {w} more are being prepared whenever the chat is quiet.",
 "put": "In WhatsApp, open a chat and choose Export chat, without media. Put the file (.txt or .zip) into this folder on the machine Hermes runs on: {f}\nThen send /twin import whatsapp again. I only keep your own messages, and none with addresses, long numbers or passwords.",
 "who": "Which of them are you? {n}\nSend it with the name, for example: /twin import whatsapp Alex", "got": "I have read {n} of your messages. I prepare them whenever the chat is quiet; /twin shows how far I am. You can delete the exports in {f} now.", "reading": "I will read them as soon as the chat has been quiet for a moment. /twin shows the result.", "read": "I have already read your older chats.",
 "import": "I can learn from your older {p} chats too, so that you don't have to wait. The archive doesn't say who wrote a message, so only do this if nobody else writes with me there. If that is so: /twin import yes"},
"de": {
 "state": {"full": "an", "light": "an, leicht (nur Wortwahl und Art, Groß- und Kleinschreibung bleibt normal)", "off": "aus (lernt weiter mit)"}, "title": "Carbon Twin: {s}",
 "alike": "Ähnlichkeit: {a} % (0 % = ein typischer Nutzer, 100 % = deine eigenen Nachrichten; Testrunden: {n}).",
 "from": "Gezählt: {n} Nachrichten.", "empty": "Noch nichts gelernt. Ich lese mit; nach etwa 20 Nachrichten fange ich an, dich zu kennen, und jede weitere schärft das Bild.",
 "react": "Kurze Reaktionen: ", "look": "Schriftbild: ", "words": "Wörter: ", "without": "Das sagst du so gut wie nie: ", "world": "Deine Welt: ", "ways": "So denkst du, verglichen mit {m} anderen Menschen:", "less": "Selten: ",
 "think": ("Nachdenken beim Umformulieren: aus, Antworten kommen so schnell wie möglich. Einschalten mit /twin denken an", "Nachdenken beim Umformulieren: an (low), Antworten dauern etwas länger. Ausschalten mit /twin denken aus"),
 "help": "/twin frag … · ideen · warum · aus · leicht · voll · denken an · vergiss 2 · lernen · einlesen · karte · löschen", "on": "Erledigt. Ab der nächsten Antwort: {s}.", "gone": "Vergessen, und ich lerne es nicht noch mal: ", "which": "Was genau? Zum Beispiel /twin vergiss 2 (eine Art) oder /twin vergiss halt (ein Wort).",
 "busy": "Ich lerne gerade schon.", "learning": "Ich lerne, sobald der Chat einen Moment ruhig ist. /twin zeigt das Ergebnis.", "few": "Zu wenig neues Material: {n} von 8 Nachrichten.",
 "ask": "Was soll ich an deiner Stelle antworten? Zum Beispiel: /twin frag würde ich ein gebrauchtes E-Bike kaufen?", "because": "Gestützt auf:", "guess": "Dazu habe ich nichts von dir gefunden, nimm es also als Vermutung.", "none": "Vom Modell kam keine brauchbare Antwort. Bitte versuch es noch mal.",
 "ideas": "Das hast du noch nicht gesagt, es könnte aber von dir sein:", "few_ideas": "Für Ideen von dir muss ich dich besser kennen: etwa 30 Nachrichten.", "used": "Für meine letzte Antwort habe ich diese Nachrichten von dir angesehen:", "unused": "Für meine letzte Antwort habe ich nichts nachgeschlagen.",
 "ear": "Gehör: Unter zehn Nachrichten, neun davon von Fremden, finde ich deine in {p} % der Fälle, bevor ich aus ihr gelernt habe (am Anfang {q} %, durch Zufall 10 %).", "met": "Weitblick: {a} von {b} versiegelten Vorhersagen sind eingetroffen. Die letzte: „{x}“", "sealed": "Weitblick: {n} Vorhersagen, was du ansprechen wirst, sind versiegelt.",
 "sure": "Das löscht alles, was ich über dich weiß. Wenn du sicher bist: /twin löschen ja", "deleted": "Alles gelöscht. Ich fange wieder bei null an.", "nocard": "Es gibt noch keine Karte.",
 "head": "Schnellstart: /twin einlesen lernt aus deinen älteren Chats, /twin einlesen whatsapp aus Chats, die du exportiert hast.",
 "pen": "Stift: {n} deiner Nachrichten als Vorlage.", "pen_soon": "Stift: fängt bei {m} deiner Nachrichten an, {n} sind fertig. Schneller geht es mit /twin einlesen whatsapp.", "pen_wait": " {w} weitere bereite ich vor, wenn der Chat ruhig ist.",
 "put": "Öffne in WhatsApp einen Chat und wähle „Chat exportieren“, ohne Medien. Leg die Datei (.txt oder .zip) auf dem Rechner, auf dem Hermes läuft, in diesen Ordner: {f}\nDann schick noch mal /twin einlesen whatsapp. Ich behalte nur deine eigenen Nachrichten, und keine mit Adressen, langen Nummern oder Passwörtern.",
 "who": "Wer davon bist du? {n}\nSchick es mit dem Namen, zum Beispiel: /twin einlesen whatsapp Alex", "got": "Ich habe {n} deiner Nachrichten gelesen. Ich bereite sie vor, wenn der Chat ruhig ist; /twin zeigt, wie weit ich bin. Die Dateien in {f} kannst du jetzt löschen.", "reading": "Ich lese sie, sobald der Chat einen Moment ruhig ist. /twin zeigt das Ergebnis.", "read": "Deine älteren Chats habe ich schon gelesen.",
 "import": "Ich kann auch aus deinen älteren Chats auf {p} lernen, dann musst du nicht warten. Im Archiv steht nicht, wer eine Nachricht geschrieben hat. Mach das also nur, wenn dort sonst niemand mit mir schreibt. Wenn das so ist: /twin einlesen ja"}}
WORDS = {"an": "full", "on": "full", "voll": "full", "full": "full", "normal": "full", "leicht": "light", "light": "light", "schwächer": "light", "weaker": "light", "aus": "off", "off": "off", "stop": "off"}


NOTE = "Your last reply reached them as these short messages, one after the other: "


def whole(messages):
    """The chat history only keeps the last message of a reply that was sent in several. An agent that sees nothing but one line from itself soon writes only one line, whatever it has found.
    So every reply is put together again from the note that went with the person's next message. -> the corrected history, or None if there is nothing to correct"""
    out, replies = list(messages), []
    for i, m in enumerate(messages):
        if not isinstance(m, dict): continue
        c = m.get("content")
        if m.get("role") == "assistant" and isinstance(c, str) and c.strip() and not m.get("tool_calls"): replies.append(i)
        if m.get("role") != "user": continue
        if isinstance(c, list): c = "\n".join(str(p.get("text") or "") for p in c if isinstance(p, dict))
        if not isinstance(c, str) or NOTE not in c: continue
        note = c.rsplit(NOTE, 1)[1].split("\n", 1)[0].strip()
        for k in reversed(replies[-5:]):                       # mostly the one right before; not if a message of a machine and its answer came in between
            last = pen.one(messages[k]["content"])
            if out[k] is messages[k] and note.endswith(" / " + last): out[k] = {**messages[k], "content": "\n".join([*note[:-len(last) - 3].split(" / "), messages[k]["content"]])}; break
    return out if any(x is not y for x, y in zip(out, messages)) else None


class Twin:
    def __init__(self, folder, ask, ui="en", quiet=180, past=None, auto=False, clock=time.time):
        """ask(instructions, text, schema, max_tokens) -> dict or None: the Hermes model · past(platform, sender) -> older messages (time, text, before),
        read once: by itself if `auto`, otherwise only after /twin import yes"""
        self.store, self.ask, self.ui, self.quiet, self.past, self.auto, self.clock = Store(f"{folder}/twin.db"), ask, ui if ui in SAY else "en", quiet, past, auto, clock
        self.say, self.last, self.running, self.replies, self.chats, self.known, self.minds, self.looked = SAY[self.ui], 0.0, {}, OrderedDict(), OrderedDict(), {}, {}, {}
        self.pens, self.sent, self.folder = {}, OrderedDict(), f"{folder}/import"
        self.watcher, self.stopped, self.learning, self.lock = None, threading.Event(), threading.Lock(), threading.Lock()

    # before a reply ------------------------------------------------------------------------------------------------------------------
    def incoming(self, raw, platform, sender, chat, turn, history=()):
        """a message has arrived: remember it, and return what the model should know for its reply"""
        who, self.last = person(platform, sender), self.clock()
        self.running[turn] = self.last
        text, spoken = own.own(raw) or ("", bool(own.VOICE.search(str(raw))))
        lang = own.language(text, self.store.get(who, "lang", ""))
        before = next((m.get("content") for m in reversed(list(history)[:-1] or []) if isinstance(m, dict) and m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"]), "")
        if text:
            newest = self.store.said(who, limit=1)
            if not newest or newest[0]["text"] != text:
                situation = (own.quoted(raw) or before)[-300:]
                self.heard(who, lang, self.store.add(who, text, lang, spoken, situation, self.clock()), text, situation, spoken)
            if lang: self.store.set(who, "lang", lang)
        self.watch(who, platform, sender)
        state, last = self.store.get(who, "state", "full"), self.sent.pop(chat, None)
        if waiting := self.store.get(who, "sent", ""):                         # also after a restart in between
            self.store.set(who, "sent", ""); c, t = json.loads(waiting)
            if c == chat: last = last or t
        if last: last = NOTE + last          # the chat history only knows the last one; whole() puts it together again
        if state == "off": return last
        p = self.profile(who, lang)
        if not p:
            if state == "full" and not spoken: self.replies[turn] = ({}, lang, frozenset(), who, chat, True)
            return last
        typed = state == "full" and not spoken
        writes = bool(typed and self.pen(who, lang))     # then the card only says how they think, the wording comes after the reply
        now, draw = p.now(turn, writes)
        if spoken or state == "light": draw = {}         # an answer to a voice note may be read aloud: their wording, but normal spelling
        self.replies[turn] = (draw, lang, p.own, who, chat, typed)
        while len(self.replies) > 50: self.replies.popitem(last=False)
        c = self.chats.setdefault((chat, lang), {"version": None, "count": 0, "shown": []})     # what was sent once stays in the chat: the whole card only at
        self.chats.move_to_end((chat, lang))                                                    # the start, when something was learned, and now and then
        while len(self.chats) > 50: self.chats.popitem(last=False)
        whole = c["version"] != (p.version, writes) or c["count"] >= AGAIN
        c["version"], c["count"] = (p.version, writes), 1 if whole else c["count"] + 1
        if whole: c["shown"] = []
        about = " ".join([text or str(raw)[:300], before[-200:] if len(look.words(text)) < 6 else ""]) if text else str(raw)[:300]
        fitting, marks = p.fitting(about, {*c["shown"], text}, FITTING if whole else FITTING - 3, writes)
        c["shown"] += marks; self.looked[who] = marks
        return "\n".join(x for x in (last, p.text(writes) if whole else "", fitting, now) if x) or None

    def mind(self, who, lang):
        with self.lock:
            if (who, lang) not in self.minds: self.minds[who, lang] = Mind(self.store, who, lang)
            return self.minds[who, lang]

    def heard(self, who, lang, number, text, situation, spoken):
        """one more message, known from now on"""
        known = (who, lang) in self.minds
        mind = self.mind(who, lang)              # read just now: then the message is already in it
        if known and (x := mind.hear(number, text, situation, self.clock(), spoken)) is not None: self.store.heard([(x, number)])

    def remember(self, who):
        """what has been learned into the file"""
        for (w, _), mind in list(self.minds.items()):
            if w == who: mind.refresh(); mind.save()

    def profile(self, who, lang):
        """the card, rebuilt when something has been learned and now and then in between"""
        r, n = self.store.rounds(who, 1), len(self.store.fresh(who))
        version = (r[0]["id"] if r else 0, self.store.get(who, "edited", 0))
        stamp = (version, n if n < 40 and not r else n // 10, int(self.clock() // 86400))
        if self.known.get((who, lang), (None,))[0] != stamp:
            p = card.Profile(self.store, who, lang, self.ui, self.mind(who, lang))
            p.version = version
            self.known[who, lang] = (stamp, p)
        return self.known[who, lang][1]

    # after a reply -------------------------------------------------------------------------------------------------------------------
    def outgoing(self, text, turn, late=lambda: False, apart=False):
        """the finished reply -> the messages to send instead, or None if nothing changes. late() -> True: the reply has already gone out as it was · apart: they are sent as separate messages, of which the chat history only knows the last. First choice is the pen; without it, or if none of its drafts is good, the reply only gets the person's look"""
        if turn not in self.replies or not isinstance(text, str): return None
        draw, lang, mine, who, chat, typed = self.replies[turn]
        if typed and (writer := self.pen(who, lang)) and own.language(text, lang) == lang:
            try: new = writer.reply(text, (lambda t: look.finish(t, draw, lang, mine)) if draw else None)
            except Exception: new = None; log.warning("the pen failed, the reply only gets the look", exc_info=True)
            self.wrote = (len(new) if new else 0, self.clock())
            if new:
                if apart and len(new) > 1 and not late():
                    self.sent[chat] = pen.flat(new); self.store.set(who, "sent", json.dumps([chat, self.sent[chat]], ensure_ascii=False))
                    while len(self.sent) > 50: self.sent.popitem(last=False)
                return new
        parts = pen.paragraphs(text)
        if not draw: new = text
        elif any(kind == "letter" for _, kind in parts): new = "\n\n".join(look.finish(t, draw, lang, mine) if kind in ("say", "long") else t for t, kind in parts)
        else: new = look.finish(text, draw, lang, mine)
        return [new] if new != text else None

    def pen(self, who, lang):
        """None until there are enough pairs; made anew when a tenth has been added"""
        n, (at, writer) = self.store.paired(who, lang), self.pens.get((who, lang), (0, None))
        if n < pen.ENOUGH or lang not in pen.HEAD: return None                    # tested in German and English only; the others keep the look
        if not writer or n < at or n > 1.1 * at: self.pens[who, lang] = (n, writer := pen.Pen(self.store.pairs(who, lang, PAIRS), lang, lambda *a: self.ask(*a, think=True) if self.store.get(who, "think", False) else self.ask(*a)))
        return writer

    def practise(self, who):
        """new messages of theirs, once more in the words of an assistant: what the pen writes from. The newest first, a few in one call"""
        s, learner = self.store, self.learner(who)
        rows = s.rows("select * from said where who=? and id>? order by ts, id", who, s.get(who, "practised", 0))
        new = [(who, lang, ts, t) for ts, lang, t in pen.turns(rows) if lang in pen.HEAD and 3 <= len(t.split()) <= 70 and not chats.SECRET.search(t)]
        if new:
            with s.db() as c: c.executemany("insert into pair(who,lang,ts,own) values(?,?,?,?)", new)
        if rows: s.set(who, "practised", max(r["id"] for r in rows))
        useless = 0
        while len(waiting := s.unpaired(who, 200)) >= BATCH and useless < 3:
            lang = waiting[0]["lang"]
            some = [w for w in waiting if w["lang"] == lang][:BATCH]
            if s.paired(who, lang) >= PAIRS and s.rows("select count(*) n from pair where who=? and lang=? and formal<>'' and ts>?", who, lang, some[0]["ts"])[0]["n"] >= PAIRS:
                s.do("update pair set formal='' where who=? and lang=? and formal is null and ts<=?", who, lang, some[0]["ts"]); continue      # older than all that is looked at anyway
            made = pen.formal(learner.ask, lang, [w["own"] for w in some])
            useless = 0 if made else useless + 1
            with s.db() as c: c.executemany("update pair set formal=? where id=?", [(f, w["id"]) for f, w in zip(made or [""] * len(some), some)])

    def whatsapp(self, who, name):
        """/twin import whatsapp: the exports in the import folder -> what to answer"""
        s, st = self.say, self.store
        Path(self.folder).mkdir(parents=True, exist_ok=True)
        if not chats.files(self.folder): return s["put"].format(f=self.folder)
        rows, choose = chats.mine(self.folder, name)
        if not rows: return s["who"].format(n=", ".join(choose)) if choose else s["put"].format(f=self.folder)
        have, lang, new = {r["own"] for r in st.rows("select own from pair where who=?", who)}, st.get(who, "lang", ""), []
        for ts, t in rows:
            lang = own.language(t, lang)
            if lang in pen.HEAD and t not in have and 3 <= len(t.split()) <= 70: new.append((who, lang, ts, t))
        new = [x for tongue in {n[1] for n in new} for x in [n for n in new if n[1] == tongue][-PAIRS - PAIRS // 3:]]
        with st.db() as c: c.executemany("insert into pair(who,lang,ts,own) values(?,?,?,?)", new)
        if not st.get(who, "lang", "") and lang: st.set(who, "lang", lang)
        return s["got"].format(n=len(new), f=self.folder)

    def done(self, turn): self.running.pop(turn, None); self.last = self.clock()

    # learning ------------------------------------------------------------------------------------------------------------------------
    def busy(self):
        """a reply is being written, or somebody has only just stopped"""
        now = self.clock()
        for turn in [t for t, at in list(self.running.items()) if now - at > 900]: self.running.pop(turn, None)      # never finished: broken off
        return bool(self.running) or now - self.last < min(20, self.quiet)

    def due(self, who):
        """once a day; after every chat in the first days, so that it gets going"""
        rounds, day = self.store.rounds(who, 6), lambda t: time.strftime("%Y-%m-%d", time.localtime(t))
        return self.learner(who).due(who) and (len(rounds) < 6 or day(rounds[0]["ts"]) != day(self.clock()) or self.store.get(who, "asked", False))

    def learner(self, who, now=False):
        """now: somebody is waiting for it, so the chat needn't be quiet"""
        return Learner(self.store, self.ask, self.mind, lambda: now or (not self.busy() and not self.stopped.is_set()), self.clock)

    def watch(self, who, platform="", sender=""):
        """wait until the chat is quiet, then learn; one watcher at a time"""
        with self.lock:
            if self.watcher and self.watcher.is_alive(): return
            run = contextvars.copy_context().run
            self.watcher = threading.Thread(target=run, args=(self._watch, who, platform, sender), daemon=True, name="carbon-twin")
            self.watcher.start()

    def _watch(self, who, platform, sender):
        try:
            while not self.stopped.wait(min(10, self.quiet / 3)):
                if self.busy() or self.clock() - self.last < self.quiet: continue
                if self.learn(who, platform, sender): return
        except Exception: log.warning("learning failed, next try after the next chat", exc_info=True)

    def learn(self, who, platform="", sender=""):
        """-> True when finished, False if the person started writing in between"""
        with self.learning:
            try:
                if self.older(who): self.start(who, platform, sender)
                self.remember(who)
                self.practise(who)
                if self.due(who) and (r := self.learner(who).round(who)): log.info("round: %d messages, likeness %s, predictions that came true: %d", r["n"], r["likeness"] and round(r["likeness"], 2), len(r["met"]))
                self.store.set(who, "asked", False)
                return True
            except Interrupted: return False

    def older(self, who):
        """may the older chats be read, and is that still to be done?"""
        return bool(self.past) and (self.auto or self.store.get(who, "import", False)) and not self.store.get(who, "past", False)

    def start(self, who, platform, sender):
        """a head start: messages from Hermes' own archive, up to the first one that was read along. Counting them takes seconds, however many there are"""
        known = self.store.said(who, limit=1000000)
        first, have, lang, new = known[0]["ts"] if known else self.clock(), {m["text"] for m in known}, "", []
        rows = [(ts, mine, own.quoted(raw) or before or "") for ts, raw, before in self.past(platform, sender) or [] if ts < first and (mine := own.own(raw))]
        for i, (ts, (text, spoken), before) in enumerate(rows):
            if ts >= first - 86400 and text in have: continue                     # the same message can carry a slightly earlier time in the archive
            lang = own.language(text, lang)
            new.append((who, ts, lang, int(spoken), text, before[-300:], 0 if len(rows) - i <= 30 - len(known) else -1))      # -1: counted, not used for tests
        with self.store.db() as c: c.executemany("insert into said(who,ts,lang,voice,text,before,round) values(?,?,?,?,?,?,?)", new)
        if new:
            self.store.do("delete from voice where who=?", who); self.store.set(who, "edited", self.clock())
            if not known: self.store.set(who, "lang", lang)
            for tongue in {k for w, k in self.minds if w == who} | {self.store.get(who, "lang", "")}:      # learned from the first message on; until that is done the old one goes on
                mind = Mind(self.store, who, tongue); mind.refresh()
                with self.lock: mind.catch_up(); self.minds[who, tongue] = mind
        self.store.set(who, "past", True)
        log.info("start: %d older messages", len(new))
        return len(new)

    def stop(self): self.stopped.set()

    # /twin ---------------------------------------------------------------------------------------------------------------------------
    def command(self, args, platform="", sender=""):
        who, s, a = person(platform, sender), self.say, (args or "").split()
        verb = a[0].lower() if a else ""
        if verb in WORDS:
            self.store.set(who, "state", WORDS[verb]); self.chats.clear()
            return s["on"].format(s=s["state"][WORDS[verb]])
        if verb in ("forget", "vergiss", "vergessen"):
            what, lang = " ".join(a[1:]).strip("\"'„“”.,").lower(), self.store.get(who, "lang", "")
            ways, words = self.mind(who, lang).striking(), {x.lower(): x for x, *_ in self.profile(who, lang).favourites}
            if what.isdigit() and 1 <= int(what) <= len(ways):
                k = ways[int(what) - 1][0]; what = MOVES[k][HABIT[self.ui]]
                self.store.set(who, "struck", self.store.get(who, "struck", []) + [k])
            elif what in words: self.store.set(who, f"manner {lang}", {**self.store.get(who, f"manner {lang}", {}), words[what]: False})
            else: return s["which"]
            self.store.set(who, "edited", self.clock())
            return s["gone"] + what
        if verb in ("think", "reasoning", "denken", "denk", "nachdenken"):
            want = WORDS.get(a[1].lower()) if len(a) > 1 else None
            if want in ("full", "off"): self.store.set(who, "think", want == "full")
            return s["think"][bool(self.store.get(who, "think", False))]
        if verb in ("ask", "frag", "frage", "would", "würde"): return self.speak(who, (args or "").split(None, 1)[1] if len(a) > 1 else "")
        if verb in ("idea", "ideas", "idee", "ideen"):
            got = self.learner(who, True).imagine(who, self.store.get(who, "lang", "") or self.ui, 3, " ".join(a[1:]))
            for x in got: self.store.do("insert into idea(who,ts,text,state) values(?,?,?,'told')", who, self.clock(), x)
            return "\n".join([s["ideas"]] + ["» " + x for x in got]) if got else s["few_ideas" if self.store.count(who) < 30 else "none"]
        if verb in ("why", "warum", "wieso"):
            return "\n".join([s["used"]] + ["» " + re.sub(r"\s*\n\s*", " / ", x)[:200] for x in self.looked.get(who, [])[::-1]]) if self.looked.get(who) else s["unused"]
        if verb in ("learn", "lernen", "lerne"):
            n = len(self.store.fresh(who))
            if self.learning.locked(): return s["busy"]
            if not self.learner(who).due(who) and not self.older(who): return s["few"].format(n=n)
            self.store.set(who, "asked", True); self.watch(who, platform, sender)
            return s["learning"]
        if verb in ("import", "importieren", "einlesen") and len(a) > 1 and a[1].lower() == "whatsapp":
            answer = self.whatsapp(who, " ".join(a[2:])); self.watch(who, platform, sender)
            return answer
        if verb in ("import", "importieren", "einlesen"):
            if not self.past or (self.store.get(who, "past", False) and self.store.rounds(who, 1)): return s["read"]
            if len(a) < 2 or a[1].lower() not in ("yes", "ja"): return s["import"].format(p=platform.capitalize())
            for key, value in (("past", False), ("import", True), ("asked", True)): self.store.set(who, key, value)
            self.watch(who, platform, sender)
            return s["reading"]
        if verb in ("card", "karte"): return self.profile(who, self.store.get(who, "lang", "")).text() or s["nocard"]
        if verb in ("delete", "löschen", "loeschen"):
            if len(a) < 2 or a[1].lower() not in ("yes", "ja"): return s["sure"]
            self.store.wipe(who); self.store.set(who, "past", True); self.known.clear(); self.chats.clear(); self.minds.clear(); self.looked.clear()
            return s["deleted"]
        return self.status(who)

    def speak(self, who, question):
        """/twin ask: what would they say, and what does that rest on?"""
        s = self.say
        if not question.strip(): return s["ask"]
        got = self.learner(who, True).speak(who, own.language(question, self.store.get(who, "lang", "") or self.ui), question)
        if not got: return s["none"]
        answer, messages = got
        day = lambda ts: time.strftime("%d.%m.%Y" if self.ui == "de" else "%Y-%m-%d", time.localtime(ts))
        proof = [f"· {day(ts)} » " + re.sub(r"\s*\n\s*", " / ", t)[:160] for t, ts in messages]
        return "\n".join([answer, ""] + ([s["because"]] + proof if proof else [s["guess"]]))

    def ear(self, who, lang):
        """ten messages, one of the person and nine of strangers: how often does it pick the right one, before it has learned from it? -> (lately, at the beginning) or None"""
        x, v = [r["heard"] for r in self.store.rows("select heard from said where who=? and lang=? and heard is not null order by ts, id", who, lang)], self.mind(who, lang).voice
        if len(x) < 20: return None
        def right(some): return sum(v.beats(h) ** 9 for h in some) / len(some)
        return right(x[-200:]), right(x[:30])

    def pen_status(self, who, lang):
        n, waiting = self.store.paired(who, lang), len(self.store.unpaired(who))
        return self.say["pen" if n >= pen.ENOUGH else "pen_soon"].format(n=n, m=pen.ENOUGH) + (self.say["pen_wait"].format(w=waiting) if waiting >= BATCH else "")

    def status(self, who):
        s, st = self.say, self.store
        lang = st.get(who, "lang", "")
        p, mind, rounds, n = self.profile(who, lang), self.mind(who, lang), st.rounds(who, 400), st.count(who)
        out = [s["title"].format(s=s["state"][st.get(who, "state", "full")])] + ([s["think"][True]] if st.get(who, "think", False) else [])
        head = [s["head"]] if self.past and not self.auto and len(rounds) < 6 and not (st.get(who, "past", False) or st.get(who, "import", False)) else []
        if not p: return "\n".join(out + [s["empty"]] + ([self.pen_status(who, lang)] if st.paired(who) or st.unpaired(who, 1) else []) + [*head, "", s["help"]])
        out.append(s["from"].format(n=n))
        out.append(self.pen_status(who, lang))
        if e := self.ear(who, lang): out.append(s["ear"].format(p=round(100 * e[0]), q=round(100 * e[1])))
        if tested := [r["likeness"] for r in rounds if r["likeness"] is not None][:9]: out.append(s["alike"].format(a=max(0, round(100 * sorted(tested)[len(tested) // 2])), n=len(tested)))
        fate = {r["state"]: r["n"] for r in st.rows("select state, count(*) n from idea where who=? group by state", who)}
        if last := st.rows("select text from idea where who=? and state='met' order by met_at desc limit 1", who): out.append(s["met"].format(a=fate["met"], b=sum(fate.get(k, 0) for k in ("met", "missed", "sealed")), x=last[0]["text"][:200]))
        elif fate.get("sealed"): out.append(s["sealed"].format(n=fate["sealed"]))
        if ways := mind.striking(): out += ["", s["ways"].format(m=mind.moves.tables.about["people"])] + [f"{i}. {MOVES[k][HABIT[self.ui]]}: {times(f, self.ui)}×" for i, (k, _, f) in enumerate(ways, 1)]
        if less := mind.moves.missing(): out.append(s["less"] + ", ".join(f"{MOVES[k][HABIT[self.ui]]} ({times(f, self.ui)}×)" for k, _, f in less))
        out.append("")
        if p.look: out.append(s["look"] + "; ".join(p.habits()))
        if p.favourites: out.append(s["words"] + ", ".join(x for x, *_ in p.favourites))
        if p.reactions: out.append(s["react"] + ", ".join(p.reactions))
        if p.without: out.append(s["without"] + ", ".join(p.without))
        if n >= 100 and (things := habits.subjects(mind.voice, mind.rows(), manner=self.learner(who).manner(who, lang))): out.append(s["world"] + ", ".join(things[:8]))
        return "\n".join(out + [*head, "", s["help"]])
