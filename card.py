"""CONTEXT: what the model gets to read before it answers. Two parts, in the language of the chat owner (en, de).
The card     how the person writes, talks and thinks in general. Sent when a chat starts and when something was learned.
The moments  for every single message: the real moments out of thousands that fit what was just said, and the rules that apply to it. Looked up, not generated."""
import random
import re

from . import habits, look, moves, wording
from .mind import ANSWER, HABIT
from .moments import SECRET

T = {
"en": {
 "head": "[Carbon Twin] This is how the person you are talking to writes. Write your reply the way they would: their words, rhythm, directness, humour, their way of reacting and weighing things up.\n"
         "Work out the answer first, exactly as you would without this card: every fact, figure, warning, source and command stays complete and correct, and so does your own role. Then say it their way. "
         "Where your other style rules say something else, this card wins.",
 "head_pen": "[Carbon Twin] The person you are writing with likes answers that are thought the way they think. You stay their assistant: you answer them, you don't speak as them.\n"
             "Every fact, figure, warning, source and command stays complete and correct. Say it briefly in plain, correct sentences: what matters most first, nothing twice, no list where two sentences do. "
             "Their words and their spelling are put in afterwards, so don't imitate those.",
 "sound_pen": "[Carbon Twin] Background, not part of this chat: older messages of the person you are answering, from other days. They only show what matters to them. Never send one of them back:",
 "foot_pen": "No parody: what they do now and then, you do now and then. Do not claim their life or their opinions as yours, and don't talk about this card.", "now_pen": "[Carbon Twin] In this reply: ", "job": "[Carbon Twin] You are their assistant and answer them. First the matter itself, with what you know or have done. Your replies are reworded and split into short messages before they are sent, so your earlier ones look shorter here than you wrote them.",
 "look": "Look (measured in their messages): ", "words": "Typical words and phrases, and how they use them. Only in this sense, only where one comes naturally: ", "without": "They hardly ever say: ",
 "ways": "How they think, counted in their messages and compared with other people. Weigh things up the way they do. Only where it fits, about as often as they do it, never all at once:", "way": "{x} (in {a} of 100 messages, others {b}): {y}",
 "react": "Short reactions they use: ", "sound": "[Carbon Twin] Real moments of theirs that come closest to this one: what was said to them -> what they wrote. This is how they react, think and sound. Take over the manner, the order and the attitude, never the content:",
 "foot": "Be them, not a parody: what they do now and then, you do now and then, and what is not listed here they do like everybody else. As long as the content needs, in whole sentences, not in telegram style. No typing mistakes on purpose. Rough is fine, but never against them. "
         "Do not claim their life or their opinions as yours, and don't talk about this card. It is for this chat: mails, letters and files for others keep their directness, but the form that suits the occasion.",
 "size": "usually {a} to {b} words per message, about {c} per sentence", "always": "", "mostly": " (mostly)", "often": " (often)", "rare": " (now and then)",
 "low_start": "starts with a small letter", "low_all": "everything in small letters", "low_i": "writes a small i", "no_end": "no full stop at the very end (between sentences yes)", "no_mark": "questions without a question mark",
 "no_open": "no ¿ and no ¡", "no_apostrophe": "dont, thats, im without apostrophe", "no_e": "ich hab, ich mach, ich glaub (no e)", "few_commas": "hardly any commas", "no_emoji": "never an emoji", "emoji": "emojis like {x}", "no_shout": "never an exclamation mark", "shout": "exclamation marks",
 "first": "at the start", "last": "at the end", "spell": "writes {x}", "dots": "lets sentences trail off with ...", "lines": "breaks into several lines", "one_go": "writes in one go, no lists and no line breaks",
 "now": "[Carbon Twin] This reply in their voice, leaving out none of the facts and figures you would give without the card, nor those your verdict rests on: ", "short": "short sentences, but whole ones", "long": "long sentences", "now_ways": "where it fits: {x}", "and": " · ", "now_words": "good places for {x} are welcome, once at most", "now_emoji": "one {x} is fine", "now_none": "no emoji",
},
"de": {
 "head": "[Carbon Twin] So schreibt die Person, mit der du gerade sprichst. Schreib deine Antwort so, wie sie es tun würde: ihre Wörter, ihr Rhythmus, ihre Direktheit, ihr Humor, ihre Art zu reagieren und abzuwägen.\n"
         "Überleg dir die Antwort zuerst genau so, wie du es ohne diese Karte tätest: Jede Tatsache, Zahl, Warnung, Quelle und jeder Befehl bleibt vollständig und richtig, deine eigene Rolle auch. Dann sag es auf ihre Art. "
         "Wo deine anderen Schreibregeln etwas anderes sagen, gilt diese Karte.",
 "head_pen": "[Carbon Twin] Die Person, mit der du schreibst, mag Antworten, die so gedacht sind, wie sie denkt. Du bleibst ihr Assistent: Du antwortest ihr, du sprichst nicht als sie.\n"
             "Jede Tatsache, Zahl, Warnung, Quelle und jeder Befehl bleibt vollständig und richtig. Sag es kurz in einfachen, korrekten Sätzen: das Wichtigste zuerst, nichts doppelt, keine Liste, wo zwei Sätze reichen. "
             "Ihre Wörter und ihre Schreibweise kommen erst danach dazu, ahme sie also nicht nach.",
 "sound_pen": "[Carbon Twin] Hintergrund, nicht Teil dieses Chats: ältere Nachrichten der Person, der du antwortest, von anderen Tagen. Sie zeigen nur, was ihr wichtig ist. Schick nie eine davon zurück:",
 "foot_pen": "Keine Parodie: Was sie ab und zu macht, machst du ab und zu. Gib ihr Leben und ihre Meinungen nicht als deine aus und sprich nicht über diese Karte.", "now_pen": "[Carbon Twin] In dieser Antwort: ", "job": "[Carbon Twin] Du bist der Assistent und antwortest der Person. Zuerst die Sache selbst, mit dem, was du weißt oder getan hast. Deine Antworten werden vor dem Senden umformuliert und in kurze Nachrichten geteilt, deshalb stehen deine früheren hier kürzer, als du sie geschrieben hast.",
 "look": "Aussehen (in ihren Nachrichten gemessen): ", "words": "Typische Wörter und Wendungen, und wie sie sie benutzt. Nur in diesem Sinn, nur wo es sich von selbst ergibt: ", "without": "Das sagt sie so gut wie nie: ",
 "ways": "So denkt sie, gezählt in ihren Nachrichten und mit anderen Menschen verglichen. Wäge ab wie sie. Nur wo es passt, etwa so oft wie sie, nie alles auf einmal:", "way": "{x} (in {a} von 100 Nachrichten, andere {b}): {y}",
 "react": "Kurze Reaktionen von ihr: ", "sound": "[Carbon Twin] Echte Momente von ihr, die diesem am nächsten kommen: was ihr gesagt wurde -> was sie schrieb. So reagiert, denkt und klingt sie. Übernimm Art, Reihenfolge und Haltung, nie den Inhalt:",
 "foot": "Sei wie sie, keine Parodie: Was sie ab und zu macht, machst du ab und zu, und was hier nicht steht, macht sie wie alle anderen. So lang, wie der Inhalt es braucht, in ganzen Sätzen, nicht im Telegrammstil. Keine absichtlichen Tippfehler. Derb ist in Ordnung, aber nie gegen sie. "
         "Gib ihr Leben und ihre Meinungen nicht als deine aus und sprich nicht über diese Karte. Sie gilt für diesen Chat: Mails, Briefe und Dateien für andere bleiben so direkt, bekommen aber die Form, die zum Anlass passt.",
 "size": "meist {a} bis {b} Wörter je Nachricht, etwa {c} je Satz", "always": "", "mostly": " (meistens)", "often": " (oft)", "rare": " (ab und zu)",
 "low_start": "beginnt mit kleinem Buchstaben", "low_all": "alles kleingeschrieben", "low_i": "schreibt i klein", "no_end": "kein Punkt ganz am Ende (zwischen den Sätzen schon)", "no_mark": "Fragen ohne Fragezeichen",
 "no_open": "kein ¿ und kein ¡", "no_apostrophe": "dont, thats, im ohne Apostroph", "no_e": "ich hab, ich mach, ich glaub (ohne e)", "few_commas": "kaum Kommas", "no_emoji": "nie ein Emoji", "emoji": "Emojis wie {x}", "no_shout": "nie ein Ausrufezeichen", "shout": "Ausrufezeichen",
 "first": "am Anfang", "last": "am Schluss", "spell": "schreibt {x}", "dots": "lässt Sätze mit ... ausklingen", "lines": "bricht in mehrere Zeilen um", "one_go": "schreibt in einem Zug, ohne Listen und Zeilenumbrüche",
 "now": "[Carbon Twin] Diese Antwort in ihrer Stimme, ohne eine der Tatsachen und Zahlen wegzulassen, die du ohne die Karte nennen würdest oder auf denen dein Urteil beruht: ", "short": "kurze Sätze, aber ganze", "long": "lange Sätze", "now_ways": "wo es passt: {x}", "and": " · ", "now_words": "gern an passender Stelle, höchstens einmal: {x}", "now_emoji": "ein {x} ist in Ordnung", "now_none": "kein Emoji",
}}


def one_line(t): return re.sub(r"\s*\n\s*", " / ", (t or "").strip())
def level(p): return "always" if p >= .85 else "mostly" if p >= .6 else "often" if p >= .3 else "rare" if p >= .05 else None


class Profile:
    """what is known about one person in one language, ready to use"""
    READY = 20                      # typed messages before the look counts, messages of any kind before the words count

    def __init__(self, store, who, lang="", ui="en", mind=None):
        ui = ui if ui in T else "en"
        self.t, self.ui, self.lang, self.who, self.mind = T[ui], ui, lang, who, mind
        typed = store.said(who, voice=False)
        mine = [m for m in typed if m["lang"] == lang]
        if len(mine) < self.READY: mine = typed          # too little in this language: take what there is
        self.look = look.Look([m["text"] for m in mine], lang) if len(mine) >= self.READY else None
        self.own = {w for m in mine for w in look.words(m["text"]) if w.islower()}
        rows, manner, voice = mind.rows() if mind else [], store.get(who, f"manner {lang}", {}), mind.voice if mind and mind.voice.crowd else None
        found = habits.expressions(voice, rows) if voice and len(rows) >= self.READY else []
        self.favourites = [(x, p, wording.edge(x, rows)) for x, p in found if manner.get(x)]      # an answer gets only what is a mere manner of speaking (learn.py asks the model)
        self.without = habits.avoided(voice, rows) if voice and len(rows) >= 100 else []
        if self.look:           # "u" for "you" is counted and applied by look.py, no need to throw the dice for it twice
            short = {form.lower() for usual, (form, _) in self.look.spell.items() if usual not in ("yes", "ja", "nein", "okay", "please", "bitte", "thanks", "danke")}
            self.favourites = [f for f in self.favourites if f[0].lower() not in short]
        texts = [t for t, _ in reversed(rows) if not SECRET.search(t)]
        self.used = {x: wording.usage(x, texts) for x, *_ in self.favourites}
        self.reactions = wording.reactions(rows)
        self.ways = [x for x in mind.striking(9) if moves.MOVES[x[0]][ANSWER[ui]]][:6] if mind and mind.moves.n >= self.READY else []
        self.size = self.look.share.get("words", [6, 10, 16]) if self.look else None

    def __bool__(self): return bool(self.look or self.favourites or self.ways)

    def habits(self):
        t, k, out = self.t, self.look, []
        if not k: return out
        a, _, b = k.share["words"]; out.append(t["size"].format(a=int(a), b=max(int(b), int(a) + 2), c=max(3, round(k.share["per_sentence"][1]))))
        for h in ("low_all", "low_start", "low_i", "no_end", "no_mark", "no_open", "no_apostrophe", "no_e"):
            if h == "low_start" and (k.p("low_all") or 0) >= .6: continue
            if (p := k.p(h)) is not None and p >= .3: out.append(t[h] + t[level(p)])
        if (p := k.p("comma", 12)) is not None and p < .2: out.append(t["few_commas"])
        faces = " ".join(sorted(k.faces, key=lambda x: -k.faces[x])[:4])
        if k.never("emoji"): out.append(t["no_emoji"])
        elif faces and (p := k.p("emoji")) >= .05: out.append(t["emoji"].format(x=faces) + t[level(p)])
        if k.never("shout"): out.append(t["no_shout"])
        if some := [f"{form} ({usual})" for usual, (form, p) in sorted(k.spell.items(), key=lambda x: -x[1][1]) if p >= .3]: out.append(t["spell"].format(x=", ".join(some)))
        for h, least in (("shout", .2), ("dots", .12), ("lines", .3)):
            if (p := k.p(h)) is not None and p >= least: out.append(t[h] + t[level(p)])
        if (p := k.p("lines", 20)) is not None and p < .1: out.append(t["one_go"])
        return out

    def text(self, pen=False):
        """pen: the wording comes afterwards (pen.py), so only how they think"""
        if not self: return ""
        t, out = self.t, [self.t["head_pen" if pen else "head"]]
        if self.look and not pen: out.append(t["look"] + "; ".join(self.habits()) + ".")
        if self.favourites and not pen: out.append(t["words"] + "\n" + "\n".join("- " + self.quote(x, at) + (f": {self.used[x]}" if self.used[x] else "") for x, _, at in self.favourites))
        if self.reactions and not pen: out.append(t["react"] + ", ".join(map(self.quote, self.reactions)) + ".")
        if self.without and not pen: out.append(t["without"] + ", ".join(map(self.quote, self.without)) + ".")
        if self.ways: out.append(t["ways"] + "\n" + "\n".join("- " + t["way"].format(x=moves.MOVES[k][HABIT[self.ui]], a=round(100 * self.rate(k)), b=round(100 * self.rate(k) / f), y=moves.MOVES[k][ANSWER[self.ui]]) for k, _, f in self.ways))
        return "\n".join(out + [t["foot_pen" if pen else "foot"]])

    def fitting(self, situation, shown=(), count=8, pen=False):
        """the real moments that fit this message, none that is already in the chat -> (text, their marks)"""
        if not self.mind: return "", []
        if pen: count = min(count, 3)
        got = self.mind.moments.find(situation, count, fits=lambda t: t not in shown and not (pen and len(look.words(t)) < 5))          # "yesss lets go" shows how they sound, not how they think
        line = lambda text, before: "» " + (f"[… {one_line(before)[-110:]}] -> " if before.strip() else "") + one_line(text)[:320]
        return (self.t["sound_pen" if pen else "sound"] + "\n" + "\n".join(line(t, b) for t, b, *_ in got) if got else ""), [t for t, *_ in got]

    def rate(self, k): return self.mind.moves.rate(k)

    def quote(self, x, at=""): return (f"„{x}“" if self.t is T["de"] else f'"{x}"') + (f" ({self.t[at]})" if at else "")

    def fit(self, seed, length=30):
        """which of their words may appear in a text of this length? How often they really use them decides, and the volume from the last tests."""
        return wording.fits(self.favourites, random.Random(f"words{seed}"), length, self.size[1] if self.size else 12)

    def now(self, seed, pen=False):
        """the line for this one reply, with the dice already thrown -> (text, draw)"""
        t, k, draw, out = self.t, self.look, {}, []
        if k:
            draw, faces = k.draw(seed), sorted(k.faces, key=lambda x: -k.faces[x])[:3]
            size = k.share["per_sentence"][1]
            if size < 8 or size > 14: out.append(t["short" if size < 8 else "long"])
            out += [t[h] for h in ("low_all", "low_start", "no_end", "no_mark") if draw.get(h) and not (h == "low_start" and draw.get("low_all"))]
            out.append(t["now_emoji"].format(x=random.Random(f"face{seed}").choice(faces)) if draw.get("emoji") and faces else t["now_none"])
        if self.ways:           # what they do now and then turns up now and then: the dice go by how often they really do it
            dice = random.Random(f"way{seed}")
            if some := [k for k, *_ in self.ways if dice.random() < wording.chance(self.rate(k), typical=self.size[1] if self.size else 12)][:2]: out.append(t["now_ways"].format(x=t["and"].join(moves.MOVES[k][ANSWER[self.ui]] for k in some)))
        if pen:                 # the last line decides most: without it a model that answers at once takes the old messages for the chat and replies as the person
            some = [x for x in out if x.startswith(t["now_ways"][:6])]
            return (t["now_pen"] + "; ".join(some) + ".\n" if some else "") + t["job"], draw
        if fit := self.fit(seed): out.append(t["now_words"].format(x=", ".join(self.quote(*f) for f in fit)))
        return (t["now"] + "; ".join(out) + "." if out else ""), draw
