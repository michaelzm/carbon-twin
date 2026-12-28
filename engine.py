"""The engine: reads along, loads the card before every reply, gives the reply its look, and learns once a day when the chat is quiet.
It knows nothing about Hermes; __init__.py connects the two."""
import contextvars
import json
import logging
import re
import threading
import time
from collections import OrderedDict

from . import card, look, own
from .learn import BATCH, Interrupted, Learner
from .store import Store, person

log = logging.getLogger("carbon-twin")
AGAIN = 8                           # the whole card again after so many replies, in between one line is enough
SAY = {
"en": {
 "state": {"full": "on", "light": "on, light (only wording and manner, capitals and end marks stay normal)", "off": "off (it keeps learning)"}, "title": "Carbon Twin: {s}",
 "alike": "Likeness: {a} % in the last test, {b} % on average of the last {n}.\n(0 % = an average person, 100 % = you, more = overdone)", "untested": "Likeness: can't be measured yet. That takes about 40 messages and something that tells you apart from an average person.",
 "from": "Learned from {n} messages in {r} rounds; {w} new ones are waiting.", "empty": "Nothing learned yet. I read along: about 20 typed messages until I know your look, a few days until I know your words and ways.",
 "react": "Short reactions: ", "look": "Look: ", "words": "Words: ", "without": "Left out: ", "ways": "Ways, proven on later messages:", "points": "points", "trial": "On trial: {a} · forgotten so far: {b}", "last": "Last forgotten: ",
 "help": "/twin off · light · full · forget 2 · learn · import · card · delete", "on": "Done. From the next reply on: {s}.", "gone": "Forgotten, and I will not learn it again: ", "which": "What exactly? For example /twin forget 2 (a way) or /twin forget kinda (a word).",
 "busy": "I am already learning.", "learning": "I will learn as soon as the chat has been quiet for a moment. /twin shows the result.", "few": "Too little new material: {n} of 8 messages.",
 "sure": "This deletes everything I know about you. If you are sure: /twin delete yes", "deleted": "Everything deleted. I start again from zero.", "nocard": "There is no card yet.",
 "head": "Head start: /twin import learns from your older chats.", "reading": "I will read them as soon as the chat has been quiet for a moment. /twin shows the result.", "read": "I have already read your older chats.",
 "import": "I can learn from your older {p} chats too, so that you don't have to wait. The archive doesn't say who wrote a message, so only do this if nobody else writes with me there. If that is so: /twin import yes"},
"de": {
 "state": {"full": "an", "light": "an, leicht (nur Wortwahl und Art, Groß- und Kleinschreibung bleibt normal)", "off": "aus (lernt weiter mit)"}, "title": "Carbon Twin: {s}",
 "alike": "Ähnlichkeit: {a} % im letzten Test, {b} % im Schnitt der letzten {n}.\n(0 % = ein Durchschnittsmensch, 100 % = du, mehr = übertrieben)", "untested": "Ähnlichkeit: noch nicht messbar. Dafür braucht es etwa 40 Nachrichten und etwas, das dich vom Durchschnitt unterscheidet.",
 "from": "Gelernt aus {n} Nachrichten in {r} Runden; {w} neue warten.", "empty": "Noch nichts gelernt. Ich lese mit: Nach etwa 20 getippten Nachrichten kenne ich dein Schriftbild, nach ein paar Tagen deine Wörter und deine Art.",
 "react": "Kurze Reaktionen: ", "look": "Schriftbild: ", "words": "Wörter: ", "without": "Lässt du weg: ", "ways": "Art, an späteren Nachrichten bewiesen:", "points": "Punkte", "trial": "Auf Probe: {a} · bisher vergessen: {b}", "last": "Zuletzt vergessen: ",
 "help": "/twin aus · leicht · voll · vergiss 2 · lernen · einlesen · karte · löschen", "on": "Erledigt. Ab der nächsten Antwort: {s}.", "gone": "Vergessen, und ich lerne es nicht noch mal: ", "which": "Was genau? Zum Beispiel /twin vergiss 2 (eine Art) oder /twin vergiss halt (ein Wort).",
 "busy": "Ich lerne gerade schon.", "learning": "Ich lerne, sobald der Chat einen Moment ruhig ist. /twin zeigt das Ergebnis.", "few": "Zu wenig neues Material: {n} von 8 Nachrichten.",
 "sure": "Das löscht alles, was ich über dich weiß. Wenn du sicher bist: /twin löschen ja", "deleted": "Alles gelöscht. Ich fange wieder bei null an.", "nocard": "Es gibt noch keine Karte.",
 "head": "Schnellstart: /twin einlesen lernt aus deinen älteren Chats.", "reading": "Ich lese sie, sobald der Chat einen Moment ruhig ist. /twin zeigt das Ergebnis.", "read": "Deine älteren Chats habe ich schon gelesen.",
 "import": "Ich kann auch aus deinen älteren Chats auf {p} lernen, dann musst du nicht warten. Im Archiv steht nicht, wer eine Nachricht geschrieben hat. Mach das also nur, wenn dort sonst niemand mit mir schreibt. Wenn das so ist: /twin einlesen ja"}}
WORDS = {"an": "full", "on": "full", "voll": "full", "full": "full", "normal": "full", "leicht": "light", "light": "light", "schwächer": "light", "weaker": "light", "aus": "off", "off": "off", "stop": "off"}


class Twin:
    def __init__(self, folder, ask, ui="en", quiet=180, past=None, auto=False, clock=time.time):
        """ask(instructions, text, schema, max_tokens) -> dict or None: the Hermes model · past(platform, sender) -> older messages (time, text, before),
        read once: by itself if `auto`, otherwise only after /twin import yes"""
        self.store, self.ask, self.ui, self.quiet, self.past, self.auto, self.clock = Store(f"{folder}/twin.db"), ask, ui if ui in SAY else "en", quiet, past, auto, clock
        self.say, self.last, self.running, self.replies, self.chats, self.known = SAY[self.ui], 0.0, {}, OrderedDict(), OrderedDict(), {}
        self.watcher, self.stopped, self.learning, self.lock = None, threading.Event(), threading.Lock(), threading.Lock()

    # before a reply ------------------------------------------------------------------------------------------------------------------
    def incoming(self, raw, platform, sender, chat, turn, history=()):
        """a message has arrived: remember it, and return what the model should know for its reply"""
        who, self.last = person(platform, sender), self.clock()
        self.running[turn] = self.last
        text, spoken = own.own(raw) or ("", bool(own.VOICE.search(str(raw))))
        lang = own.language(text, self.store.get(who, "lang", ""))
        if text:
            before = next((m.get("content") for m in reversed(list(history)[:-1] or []) if isinstance(m, dict) and m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"]), "")
            newest = self.store.said(who, limit=1)
            if not newest or newest[0]["text"] != text: self.store.add(who, text, lang, spoken, (own.quoted(raw) or before)[-300:], self.clock())
            if lang: self.store.set(who, "lang", lang)
        self.watch(who, platform, sender)
        state = self.store.get(who, "state", "full")
        if state == "off": return None
        p = self.profile(who, lang)
        if not p: return None
        now, draw = p.now(turn)
        if spoken or state == "light": draw = {}         # an answer to a voice note may be read aloud: their wording, but normal spelling
        self.replies[turn] = (draw, lang, p.own)
        while len(self.replies) > 50: self.replies.popitem(last=False)
        version, count = self.chats.get((chat, lang), (None, 0))         # what was sent once stays in the chat: the whole card only at the start, when
        whole = version != p.version or count >= AGAIN                    # something was learned, and now and then
        self.chats[chat, lang] = (p.version, 1 if whole else count + 1)
        while len(self.chats) > 50: self.chats.popitem(last=False)
        return "\n".join(x for x in (p.text() if whole else "", now) if x) or None

    def profile(self, who, lang):
        """the card, rebuilt when something has been learned and now and then in between"""
        r, n = self.store.rounds(who, 1), len(self.store.fresh(who))
        version = (r[0]["id"] if r else 0, self.store.get(who, "edited", 0))
        stamp = (version, n if n < 40 and not r else n // 10, int(self.clock() // 86400))
        if self.known.get((who, lang), (None,))[0] != stamp:
            p = card.Profile(self.store, who, lang, ui=self.ui)
            p.version = version
            self.known[who, lang] = (stamp, p)
        return self.known[who, lang][1]

    # after a reply -------------------------------------------------------------------------------------------------------------------
    def outgoing(self, text, turn):
        """the finished reply -> the same reply with the person's look, or None if nothing changes"""
        if turn not in self.replies or not isinstance(text, str): return None
        draw, lang, mine = self.replies[turn]
        new = look.finish(text, draw, lang, mine) if draw else text
        return new if new != text else None

    def done(self, turn): self.running.pop(turn, None); self.last = self.clock()

    # learning ------------------------------------------------------------------------------------------------------------------------
    def busy(self):
        """a reply is being written, or somebody has only just stopped"""
        now = self.clock()
        for turn in [t for t, at in list(self.running.items()) if now - at > 900]: self.running.pop(turn, None)      # never finished: broken off
        return bool(self.running) or now - self.last < min(20, self.quiet)

    def due(self, who):
        """once a day; after every chat in the first days and while a lot is waiting, so that it gets going"""
        rounds, day = self.store.rounds(who, 6), lambda t: time.strftime("%Y-%m-%d", time.localtime(t))
        return self.learner(who).due(who) and (len(rounds) < 6 or len(self.store.fresh(who)) >= 2 * BATCH or day(rounds[0]["ts"]) != day(self.clock()) or self.store.get(who, "asked", False))

    def learner(self, who):
        make = lambda who, lang, learned: card.Profile(self.store, who, lang, learned, self.ui)
        return Learner(self.store, self.ask, make, {"de": "German", "en": "English"}[self.ui], lambda: not self.busy() and not self.stopped.is_set())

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

    def learn(self, who, platform="", sender="", most=40):
        """-> True when finished, False if the person started writing in between"""
        with self.learning:
            try:
                if self.older(who): self.start(who, platform, sender)
                while most and self.due(who):
                    r, most = self.learner(who).round(who), most - 1
                    if not r: break
                    log.info("round: %d messages, likeness %s, new %d, used %d, forgotten %d", r["n"], r["likeness"] and round(r["likeness"], 2), len(r["new"]), len(r["used"]), len(r["forgotten"]))
                self.store.set(who, "asked", False)
                return True
            except Interrupted: return False

    def older(self, who):
        """may the older chats be read, and is that still to be done?"""
        return bool(self.past) and (self.auto or self.store.get(who, "import", False)) and not self.store.get(who, "past", False)

    def start(self, who, platform, sender):
        """a head start: messages from Hermes' own archive, up to the first one that was read along; they come before the waiting ones"""
        known, waiting, n, lang = self.store.said(who), self.store.fresh(who), 0, ""
        first, have = known[0]["ts"] if known else self.clock(), {m["text"] for m in known}
        rows = [(ts, mine, own.quoted(raw) or before or "") for ts, raw, before in self.past(platform, sender) or [] if ts < first and (mine := own.own(raw))]
        rows = [r for r in rows if r[0] < first - 86400 or r[1][0] not in have]            # the same message can carry a slightly earlier time in the archive
        if rows: self.store.do("delete from said where who=? and round=0", who)
        for ts, (text, spoken), before in rows:
            lang = own.language(text, lang)
            self.store.add(who, text, lang, spoken, before[-300:], ts); n += 1
        for m in waiting if rows else (): self.store.add(who, m["text"], m["lang"], m["voice"], m["before"], m["ts"])
        self.store.set(who, "past", True)
        log.info("start: %d older messages", n)
        return n

    def stop(self): self.stopped.set()

    # /twin ---------------------------------------------------------------------------------------------------------------------------
    def command(self, args, platform="", sender=""):
        who, s, a = person(platform, sender), self.say, (args or "").split()
        verb = a[0].lower() if a else ""
        if verb in WORDS:
            self.store.set(who, "state", WORDS[verb]); self.chats.clear()
            return s["on"].format(s=s["state"][WORDS[verb]])
        if verb in ("forget", "vergiss", "vergessen"):
            used, what, lang = self.store.traits(who, "used"), " ".join(a[1:]).strip("\"'„“”.,").lower(), self.store.get(who, "lang", "")
            if what.isdigit() and 1 <= int(what) <= len(used):
                t = used[int(what) - 1]; what = t["text"]
                self.store.do("update trait set state='banned', left_at=? where id=?", self.clock(), t["id"])
            elif what in [x for x, *_ in self.profile(who, lang).favourites]: self.store.set(who, f"manner {lang}", {**self.store.get(who, f"manner {lang}", {}), what: False})
            else: return s["which"]
            self.store.set(who, "edited", self.clock())
            return s["gone"] + what
        if verb in ("learn", "lernen", "lerne"):
            n = len(self.store.fresh(who))
            if self.learning.locked(): return s["busy"]
            if not self.learner(who).due(who) and not self.older(who): return s["few"].format(n=n)
            self.store.set(who, "asked", True); self.watch(who, platform, sender)
            return s["learning"]
        if verb in ("import", "importieren", "einlesen"):
            if not self.past or (self.store.get(who, "past", False) and self.store.rounds(who, 1)): return s["read"]
            if len(a) < 2 or a[1].lower() not in ("yes", "ja"): return s["import"].format(p=platform.capitalize())
            for key, value in (("past", False), ("import", True), ("asked", True)): self.store.set(who, key, value)
            self.watch(who, platform, sender)
            return s["reading"]
        if verb in ("card", "karte"): return self.profile(who, self.store.get(who, "lang", "")).text() or s["nocard"]
        if verb in ("delete", "löschen", "loeschen"):
            if len(a) < 2 or a[1].lower() not in ("yes", "ja"): return s["sure"]
            self.store.wipe(who); self.store.set(who, "past", True); self.known.clear(); self.chats.clear()
            return s["deleted"]
        return self.status(who)

    def status(self, who):
        s, st = self.say, self.store
        p, rounds, used = self.profile(who, st.get(who, "lang", "")), st.rounds(who, 400), st.traits(who, "used")
        out = [s["title"].format(s=s["state"][st.get(who, "state", "full")])]
        tested = [r["likeness"] for r in rounds if r["likeness"] is not None][:7]
        head = [s["head"]] if self.past and not self.auto and len(rounds) < 6 and not (st.get(who, "past", False) or st.get(who, "import", False)) else []
        if not rounds and not p: return "\n".join(out + [s["empty"], *head, "", s["help"]])
        show = lambda x: max(0, round(100 * x))
        alike = s["alike"].format(a=show(tested[0]), b=show(sum(tested) / len(tested)), n=len(tested)) if tested else s["untested"]
        out.append(re.sub(r",[^\n]*1\.", ".", alike) if len(tested) == 1 else alike)
        out.append(s["from"].format(n=sum(r["n"] for r in rounds), r=len(rounds), w=len(st.fresh(who))))
        if p.look: out += ["", s["look"] + "; ".join(p.habits())]
        if p.favourites: out.append(s["words"] + ", ".join(x for x, *_ in p.favourites))
        if p.reactions: out.append(s["react"] + ", ".join(p.reactions))
        if p.without: out.append(s["without"] + ", ".join(p.without))
        if used: out += ["", s["ways"]] + [f"{i}. {t['text']} ({t['points']:.1f} {s['points']})" for i, t in enumerate(used, 1)]
        gone = st.rows("select text from trait where who=? and state='past' order by left_at desc", who)
        out += ["", s["trial"].format(a=len(st.traits(who, "new")), b=len(gone))]
        if gone: out.append(s["last"] + gone[0]["text"])
        return "\n".join(out + [*head, "", s["help"]])
