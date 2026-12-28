"""MOVES: what somebody does in a message, whatever it is about: asks for the reason, doubts, decides, jokes, thinks ahead ...

Ask a language model to describe a person and it writes a horoscope: true for this one and for the next one. (Measured: rules written by the model fitted another
person almost as well as the right one.) So nobody describes here, everything is counted and compared with a norm, the way a psychological test is scored:
  1 Fifty moves from conversation analysis, speech act and appraisal theory. A language model marked them once in many thousand messages of strangers.
  2 Those marks were distilled into look-up tables (tools/moves.py): one weight per move and piece of language. Marking a message is a sum of looked-up numbers.
    A move is only used if the tables agree with the model on people they have never seen ("trust" in the file, a correlation over people of at least .4).
  3 The same tables marked thousands of people: that is the norm, how often each move is usual and how much people differ in it.
  4 A person's profile is how far they are from the norm, in deviations. Few messages count little (the norm fills in), many count fully.
What is far from the norm says who somebody is, and what they would look at first when they answer."""
import json
import math
from array import array
from pathlib import Path

from .voice import raw

PLACES = 1 << 14                         # the pieces of voice.py in a smaller table
FADE = .5 ** (1 / 1500)                  # a message this many messages back counts half: people change, slowly
# move: (what it is, for the model that marks) · (their habit, en) · (how it shows in an answer, en) · (habit, de) · (answer, de)
MOVES = {
"fact": ("asks for a fact or a definition", "asks for plain facts", "", "fragt nach nackten Fakten", ""),
"how": ("asks how to do something", "asks how things are done", "say how it is done, not only that it can be done", "fragt, wie man etwas macht", "sag, wie es geht, nicht nur, dass es geht"),
"why": ("asks for the reason, the cause or how something works inside", "wants to know why", "give the reason along with it, before they ask", "will wissen, warum", "nenn den Grund gleich mit, bevor sie fragt"),
"opinion": ("asks for an opinion or a recommendation", "asks for opinions and recommendations", "say clearly what you would take", "fragt nach Meinung und Empfehlung", "sag klar, was du nehmen würdest"),
"compare": ("compares two things or asks which one is better", "compares", "put the options side by side and name the better one", "vergleicht", "stell die Möglichkeiten nebeneinander und nenn die bessere"),
"proof": ("asks for proof, a source, a number or checks whether something is really true", "wants proof and checks", "say what it rests on: number or source", "will Belege und prüft nach", "sag, worauf es sich stützt: Zahl oder Quelle"),
"example": ("asks for an example or a demonstration", "wants examples", "give one concrete example", "will Beispiele", "gib ein konkretes Beispiel"),
"options": ("asks for other options, alternatives or more ideas", "asks for other options", "name one alternative", "fragt nach Alternativen", "nenn eine Alternative"),
"back": ("asks back what exactly is meant, or for missing details", "asks back until it is precise", "name exactly what you mean, no vague words", "fragt nach, bis es genau ist", "benenne genau, was du meinst, nichts Vages"),
"order": ("gives a direct order (do this, write that)", "gives orders without detours", "straight to the point, no introduction", "gibt Aufträge ohne Umwege", "direkt zur Sache, keine Einleitung"),
"context": ("explains the background or their situation first", "explains the background first", "one sentence of background first", "erklärt zuerst den Hintergrund", "ein Satz Hintergrund vorweg"),
"report": ("reports what happened, a result or an error", "reports what happened", "say what was found, in the order it happened", "berichtet, was passiert ist", "sag, was herauskam, in der Reihenfolge, wie es war"),
"limits": ("sets conditions or limits (only, without, at most, must)", "sets conditions", "name the conditions and exceptions", "stellt Bedingungen", "nenn die Bedingungen und Ausnahmen"),
"shorter": ("wants it shorter, simpler or without extras", "wants it short and simple", "leave out everything that isn't needed", "will es kurz und einfach", "lass alles weg, was nicht nötig ist"),
"deeper": ("wants it longer, deeper or more detailed", "wants to go deeper", "go one level deeper than usual", "will es ausführlicher", "geh eine Ebene tiefer als üblich"),
"revise": ("wants something that was given to be changed or done again", "keeps changing and polishing", "", "lässt nachbessern", ""),
"correct": ("corrects a mistake of the other", "corrects mistakes", "correct a wrong assumption at once", "korrigiert Fehler", "stell eine falsche Annahme gleich richtig"),
"contradict": ("disagrees or contradicts", "contradicts", "disagree openly when something doesn't add up", "widerspricht", "widersprich offen, wenn etwas nicht stimmt"),
"doubt": ("doubts, is sceptical or suspects something", "doubts", "say what looks doubtful about it", "zweifelt", "sag, was daran zweifelhaft ist"),
"agree": ("agrees, accepts or confirms", "agrees quickly", "begin with a short yes or no", "stimmt schnell zu", "fang mit einem kurzen Ja oder Nein an"),
"thank": ("thanks or praises", "thanks and praises", "a friendly word is welcome", "bedankt sich und lobt", "ein freundliches Wort darf sein"),
"complain": ("complains or shows annoyance or impatience", "gets annoyed", "a grumble about the thing itself is fine", "ärgert sich", "über die Sache darf gemeckert werden"),
"joke": ("jokes, exaggerates for fun, is ironic or sarcastic", "jokes", "a dry joke in passing", "macht Witze", "ein trockener Witz nebenbei"),
"advise": ("gives advice or suggests a solution", "gives advice", "end with one concrete advice", "gibt Rat", "schließ mit einem konkreten Rat"),
"explain": ("explains something to the other", "explains", "explain how it hangs together", "erklärt", "erklär, wie es zusammenhängt"),
"because": ("gives a reason for their own view or wish", "gives reasons", "give a reason for every judgement", "begründet", "begründe jedes Urteil"),
"judge": ("states a clear judgement or opinion of their own", "judges clearly", "the verdict first", "urteilt klar", "das Urteil zuerst"),
"decide": ("decides something or announces what they will do", "decides", "decide instead of only listing", "entscheidet", "entscheide, statt nur aufzuzählen"),
"whatif": ("plays with an idea of their own, a what-if or a hypothesis", "plays with what-ifs", "add one what-if", "spielt mit Was-wäre-wenn", "häng ein Was-wäre-wenn an"),
"next": ("thinks ahead to the next step, a plan or a later use", "thinks ahead", "name the next step", "denkt voraus", "nenn den nächsten Schritt"),
"cost": ("minds money, time or effort", "minds money, time and effort", "say what it costs in money, time or effort", "achtet auf Geld, Zeit und Aufwand", "sag, was es an Geld, Zeit oder Mühe kostet"),
"risk": ("minds risk, safety or what could go wrong", "thinks of what could go wrong", "say what can go wrong", "denkt an das, was schiefgehen kann", "sag, was schiefgehen kann"),
"principle": ("speaks in general terms, states a rule or principle", "turns things into principles", "boil it down to a rule of thumb", "macht Grundsätze daraus", "bring es auf eine Faustregel"),
"analogy": ("uses an analogy or refers to something known", "uses comparisons", "compare it with something everybody knows", "erklärt mit Vergleichen", "vergleich es mit etwas, das jeder kennt"),
"sum": ("sums up or checks their understanding (so that means ...)", "sums up", "sum it up in one sentence", "fasst zusammen", "fass es in einem Satz zusammen"),
"several": ("puts several questions or wishes into one message", "packs several things into one message", "answer everything in one go", "packt mehreres in eine Nachricht", "alles in einem Rutsch beantworten"),
"unsure": ("admits not knowing or being unsure", "admits not knowing", "say openly what is uncertain", "gibt Unwissen zu", "sag offen, was unsicher ist"),
"own": ("refers to their own experience or habits", "speaks from experience", "", "spricht aus Erfahrung", ""),
"exact": ("insists on precision, completeness or a certain form", "insists on precision", "exact figures, nothing rounded", "besteht auf Genauigkeit", "genaue Zahlen, nichts gerundet"),
"quick": ("wants the quick, practical way rather than the perfect one", "prefers the quick, practical way", "the quick, practical way first", "mag den schnellen, praktischen Weg", "der schnelle, praktische Weg zuerst"),
"polite": ("softens a request politely (please, could you, would be nice)", "asks politely", "a polite tone", "bittet höflich", "ein höflicher Ton"),
"refuse": ("refuses, ends the subject or changes it abruptly", "ends subjects abruptly", "stop when everything is said", "beendet Themen abrupt", "hör auf, wenn alles gesagt ist"),
"pointer": ("points to a source, a document, a link or another place", "points to sources", "say where one can read on", "verweist auf Quellen", "sag, wo man weiterlesen kann"),
"tell": ("tells the other step by step what to do or type", "gives step-by-step instructions", "in steps one can follow", "leitet Schritt für Schritt an", "in Schritten, denen man folgen kann"),
"comfort": ("encourages, reassures or shows sympathy", "encourages", "a reassuring word when there is trouble", "macht Mut", "ein beruhigendes Wort, wenn es Ärger gibt"),
"warn": ("warns the other", "warns", "the warning first", "warnt", "die Warnung zuerst"),
"curious": ("asks out of curiosity, beyond any practical need", "is curious beyond the practical", "add one surprising side fact, if you know a true one", "ist neugierig über das Nötige hinaus", "ein überraschendes Detail dazu, wenn du ein wahres kennst"),
"rethink": ("corrects themselves or changes their mind", "changes their mind openly", "", "ändert offen ihre Meinung", ""),
"people": ("refers to other people, what they say, need or think", "thinks of the people involved", "say what it means for the others involved", "denkt an die Beteiligten", "sag, was es für die anderen bedeutet"),
"strong": ("uses strong, blunt or emotional words", "uses strong words", "blunt words are fine", "wird deutlich", "deutliche Worte sind in Ordnung"),
}
KEYS = list(MOVES)


class Tables:
    """crowd/<language>.moves: weights per move and place (one signed byte), the norm, and how sure a rate is after n messages"""
    known = {}

    def __new__(cls, lang):
        if lang not in cls.known:
            file, me = Path(__file__).parent / "crowd" / f"{lang}.moves", None
            if file.is_file():
                head, _, body = file.read_bytes().partition(b"\n")
                me = super().__new__(cls); me.about = json.loads(head); me.keys = me.about["moves"]
                me.weights = [array("b", body[i * PLACES:(i + 1) * PLACES]) for i in range(len(me.keys))]
            cls.known[lang] = me
        return cls.known[lang]

    def mark(self, t):
        """{move: 0..1}, how clearly a message makes each move"""
        ps = {p & (PLACES - 1) for p in raw(t)}
        size, out = math.sqrt(max(1, len(ps))), {}
        for k, w, scale, bias in zip(self.keys, self.weights, self.about["scale"], self.about["bias"]):
            out[k] = 1 / (1 + math.exp(-max(-30, min(30, bias + scale * sum(w[p] for p in ps) / size))))
        return out


class Profile:
    """how far somebody is from the norm. Adding a message is adding fifty numbers."""
    def __init__(self, lang, state=None):
        self.tables = Tables(lang)
        self.n, self.sums = state or (0, {})

    def add(self, t):
        if self.tables:
            for k, p in self.tables.mark(t).items(): self.sums[k] = self.sums.get(k, 0) * FADE + p
        self.n = self.n * FADE + 1

    def rate(self, k):
        """share of messages with this move; the norm counts as much as `prior` messages"""
        i = self.tables.keys.index(k)
        usual, prior = self.tables.about["usual"][i], self.tables.about["prior"][i]
        return (self.sums.get(k, 0) + prior * usual) / (self.n + prior)

    def far(self, k):
        """deviations from the norm: +2 = more than about 98 of 100 people. What the tables measure less reliably counts less"""
        i = self.tables.keys.index(k)
        return (self.rate(k) - self.tables.about["usual"][i]) / self.tables.about["spread"][i] * self.tables.about["trust"][i]

    def striking(self, most=6, least=.8):
        """[(move, deviations, times as often as usual)], the farthest above the norm first"""
        if not self.tables: return []
        got = sorted(((k, self.far(k)) for k in self.tables.keys), key=lambda x: -x[1])
        return [(k, z, self.rate(k) / self.tables.about["usual"][self.tables.keys.index(k)]) for k, z in got if z >= least][:most]

    def missing(self, most=3, least=.8):
        """what they do much less than others"""
        if not self.tables: return []
        got = sorted(((k, self.far(k)) for k in self.tables.keys if self.tables.about["usual"][self.tables.keys.index(k)] >= .04), key=lambda x: x[1])
        return [(k, z, self.rate(k) / self.tables.about["usual"][self.tables.keys.index(k)]) for k, z in got if z <= -least][:most]
