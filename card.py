"""The card: everything Carbon Twin knows about a person, as a short text the model reads before it answers. In the language of the chat owner (en, de)."""
import random
import re

from . import look, wording

SECRET = re.compile(r"passwor|passwd|\bpw\b|\bpin\b|\bpuk\b|\btan\b|\bcode\b|token|\bkey\b|iban|login|kennwort|konto|contrase|clave|mot de passe|senha|wachtwoord|has[lł]|şifre|lösenord|kata sandi|парол|\d{4,}|@|https?:|www\.|```", re.I)
T = {
"en": {
 "head": "[Carbon Twin] This is how the person you are talking to writes. Write your reply the way they would: their words, rhythm, directness, humour, their way of reacting and weighing things up.\n"
         "Work out the answer first, exactly as you would without this card: every fact, figure, warning, source and command stays complete and correct, and so does your own role. Then say it their way. "
         "Where your other style rules say something else, this card wins.",
 "look": "Look (measured in their messages): ", "words": "Typical words and phrases, and how they use them. Only in this sense, only where one comes naturally: ", "without": "They leave out: ", "ways": "Ways (proven on later messages):",
 "react": "Short reactions they use: ", "sound": "This is what they sound like. Only for the sound, never use the content:",
 "foot": "Be them, not a parody: what they do now and then, you do now and then, and what is not listed here they do like everybody else. As long as the content needs, in whole sentences, not in telegram style. No typing mistakes on purpose. Rough is fine, but never against them. "
         "Do not claim their life or their opinions as yours, and don't talk about this card. It is for this chat: mails, letters and files for others keep their directness, but the form that suits the occasion.",
 "size": "usually {a} to {b} words per message, about {c} per sentence", "always": "", "mostly": " (mostly)", "often": " (often)", "rare": " (now and then)",
 "low_start": "starts with a small letter", "low_all": "everything in small letters", "low_i": "writes a small i", "no_end": "no full stop at the very end (between sentences yes)", "no_mark": "questions without a question mark",
 "no_open": "no ¿ and no ¡", "no_apostrophe": "dont, thats, im without apostrophe", "no_e": "ich hab, ich mach, ich glaub (no e)", "few_commas": "hardly any commas", "no_emoji": "never an emoji", "emoji": "emojis like {x}", "no_shout": "never an exclamation mark", "shout": "exclamation marks",
 "first": "at the start", "last": "at the end", "spell": "writes {x}", "dots": "lets sentences trail off with ...", "lines": "breaks into several lines", "one_go": "writes in one go, no lists and no line breaks",
 "now": "[Carbon Twin] This reply in their voice, leaving out none of the facts and figures you would give without the card: ", "short": "short sentences, but whole ones", "long": "long sentences", "now_words": "good places for {x} are welcome, once at most", "now_emoji": "one {x} is fine", "now_none": "no emoji",
},
"de": {
 "head": "[Carbon Twin] So schreibt die Person, mit der du gerade sprichst. Schreib deine Antwort so, wie sie es tun würde: ihre Wörter, ihr Rhythmus, ihre Direktheit, ihr Humor, ihre Art zu reagieren und abzuwägen.\n"
         "Überleg dir die Antwort zuerst genau so, wie du es ohne diese Karte tätest: Jede Tatsache, Zahl, Warnung, Quelle und jeder Befehl bleibt vollständig und richtig, deine eigene Rolle auch. Dann sag es auf ihre Art. "
         "Wo deine anderen Schreibregeln etwas anderes sagen, gilt diese Karte.",
 "look": "Aussehen (in ihren Nachrichten gemessen): ", "words": "Typische Wörter und Wendungen, und wie sie sie benutzt. Nur in diesem Sinn, nur wo es sich von selbst ergibt: ", "without": "Das lässt sie weg: ", "ways": "Art (an späteren Nachrichten bewiesen):",
 "react": "Kurze Reaktionen von ihr: ", "sound": "So klingt sie. Nur für den Klang, nie den Inhalt übernehmen:",
 "foot": "Sei wie sie, keine Parodie: Was sie ab und zu macht, machst du ab und zu, und was hier nicht steht, macht sie wie alle anderen. So lang, wie der Inhalt es braucht, in ganzen Sätzen, nicht im Telegrammstil. Keine absichtlichen Tippfehler. Derb ist in Ordnung, aber nie gegen sie. "
         "Gib ihr Leben und ihre Meinungen nicht als deine aus und sprich nicht über diese Karte. Sie gilt für diesen Chat: Mails, Briefe und Dateien für andere bleiben so direkt, bekommen aber die Form, die zum Anlass passt.",
 "size": "meist {a} bis {b} Wörter je Nachricht, etwa {c} je Satz", "always": "", "mostly": " (meistens)", "often": " (oft)", "rare": " (ab und zu)",
 "low_start": "beginnt mit kleinem Buchstaben", "low_all": "alles kleingeschrieben", "low_i": "schreibt i klein", "no_end": "kein Punkt ganz am Ende (zwischen den Sätzen schon)", "no_mark": "Fragen ohne Fragezeichen",
 "no_open": "kein ¿ und kein ¡", "no_apostrophe": "dont, thats, im ohne Apostroph", "no_e": "ich hab, ich mach, ich glaub (ohne e)", "few_commas": "kaum Kommas", "no_emoji": "nie ein Emoji", "emoji": "Emojis wie {x}", "no_shout": "nie ein Ausrufezeichen", "shout": "Ausrufezeichen",
 "first": "am Anfang", "last": "am Schluss", "spell": "schreibt {x}", "dots": "lässt Sätze mit ... ausklingen", "lines": "bricht in mehrere Zeilen um", "one_go": "schreibt in einem Zug, ohne Listen und Zeilenumbrüche",
 "now": "[Carbon Twin] Diese Antwort in ihrer Stimme, ohne eine der Tatsachen und Zahlen wegzulassen, die du ohne die Karte nennen würdest: ", "short": "kurze Sätze, aber ganze", "long": "lange Sätze", "now_words": "gern an passender Stelle, höchstens einmal: {x}", "now_emoji": "ein {x} ist in Ordnung", "now_none": "kein Emoji",
}}


def level(p): return "always" if p >= .85 else "mostly" if p >= .6 else "often" if p >= .3 else "rare" if p >= .05 else None


class Profile:
    """what is known about one person in one language, ready to use"""
    READY = 20                      # typed messages before the look counts, messages of any kind before the words count

    def __init__(self, store, who, lang="", learned=False, ui="en"):
        """learned: only what was known before the messages that are still waiting to be learned from (for the test)"""
        self.t, self.lang, self.who = T.get(ui, T["en"]), lang, who
        typed = store.said(who, voice=False, learned=learned)
        mine = [m for m in typed if m["lang"] == lang]
        if len(mine) < self.READY: mine = typed          # too little in this language: take what there is
        self.look = look.Look([m["text"] for m in mine], lang) if len(mine) >= self.READY else None
        self.own = {w for m in mine for w in look.words(m["text"]) if w.islower()}
        every = [m for m in store.said(who, learned=True) if m["average"]]
        same = [m for m in every if m["lang"] == lang]
        day = lambda m: int(m["ts"] // 86400)
        self.favourites, self.without = wording.compare(same if len(same) >= self.READY else [])
        if not learned:         # An answer gets only what is a mere manner of speaking (learn.py asks the model). The test rewrites their own requests: there "can you" is right.
            manner = store.get(who, f"manner {lang}", {})
            self.favourites = [f for f in self.favourites if manner.get(f[0])]
        if self.look:           # "u" for "you" is counted and applied by look.py, no need to throw the dice for it twice
            short = {form.lower() for usual, (form, _) in self.look.spell.items() if usual not in ("yes", "ja", "nein", "okay", "please", "bitte", "thanks", "danke")}
            self.favourites = [f for f in self.favourites if f[0] not in short]
        texts = [m["text"] for m in reversed(same) if not SECRET.search(m["text"])]
        self.used = {x: wording.usage(x, texts) for x, *_ in self.favourites}
        self.volume = store.get(who, "volume", 1.0)
        self.reactions = wording.reactions([(m["text"], day(m)) for m in store.said(who, lang, learned=learned)])
        self.traits = [t["reply"] or t["text"] for t in store.traits(who, "used")][:8]
        self.examples = self.choose([m for m in mine if m["lang"] == lang]) or self.choose([m for m in same if m["voice"]])
        self.size = self.look.share.get("words", [6, 10, 16]) if self.look else None

    def __bool__(self): return bool(self.look or self.favourites or self.traits)

    def choose(self, messages, count=5):
        """a few real messages: typical in look, different from each other, from different days; another selection every day"""
        pool = [m for m in messages[-250:] if 4 <= len(look.words(m["text"])) <= 32 and not SECRET.search(m["text"])]
        if len(pool) < count: return []
        fav = {x for x, *_ in self.favourites}
        def typical(m):
            x = look.measure(m["text"], self.lang) if self.look else {}
            habits = [k for k in x if k in self.look.share and k not in ("words", "per_sentence")]
            return sum(1 - abs(x[k] - self.look.share[k]) for k in habits) / max(1, len(habits)) + .15 * len(fav & wording.grams(m["text"]))
        dice = random.Random(f"{self.who}{int(messages[-1]['ts'] // 86400)}")
        ranked, out = sorted(pool, key=lambda m: -typical(m) - .25 * dice.random()), []
        for m in ranked:
            w = {x.lower() for x in look.words(m["text"])}
            if all(len(w & {x.lower() for x in look.words(o["text"])}) <= .4 * len(w) for o in out): out.append(m)
            if len(out) == count: break
        return [re.sub(r"\s*\n\s*", " / ", m["text"]) for m in out]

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

    def text(self):
        if not self: return ""
        t, out = self.t, [self.t["head"]]
        if self.look: out.append(t["look"] + "; ".join(self.habits()) + ".")
        if self.favourites: out.append(t["words"] + "\n" + "\n".join("- " + self.quote(x, at) + (f": {self.used[x]}" if self.used[x] else "") for x, _, at in self.favourites))
        if self.reactions: out.append(t["react"] + ", ".join(map(self.quote, self.reactions)) + ".")
        if self.without: out.append(t["without"] + ", ".join(map(self.quote, self.without)) + ".")
        if self.traits: out.append(t["ways"] + "\n" + "\n".join("- " + x for x in self.traits))
        if self.examples: out.append(t["sound"] + "\n" + "\n".join("» " + x for x in self.examples))
        return "\n".join(out + [t["foot"]])

    def quote(self, x, at=""): return (f"„{x}“" if self.t is T["de"] else f'"{x}"') + (f" ({self.t[at]})" if at else "")

    def fit(self, seed, length=30):
        """which of their words may appear in a text of this length? How often they really use them decides, and the volume from the last tests."""
        return wording.fits(self.favourites, random.Random(f"words{seed}"), length * self.volume, self.size[1] if self.size else 12)

    def now(self, seed):
        """the line for this one reply, with the dice already thrown -> (text, draw)"""
        t, k, draw, out = self.t, self.look, {}, []
        if k:
            draw, faces = k.draw(seed), sorted(k.faces, key=lambda x: -k.faces[x])[:3]
            size = k.share["per_sentence"][1]
            if size < 8 or size > 14: out.append(t["short" if size < 8 else "long"])
            out += [t[h] for h in ("low_all", "low_start", "no_end", "no_mark") if draw.get(h) and not (h == "low_start" and draw.get("low_all"))]
            out.append(t["now_emoji"].format(x=random.Random(f"face{seed}").choice(faces)) if draw.get("emoji") and faces else t["now_none"])
        if fit := self.fit(seed): out.append(t["now_words"].format(x=", ".join(self.quote(*f) for f in fit)))
        return (t["now"] + "; ".join(out) + "." if out else ""), draw
