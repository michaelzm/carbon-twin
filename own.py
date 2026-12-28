"""Which part of an incoming message are the person's own words? Only that may be learned from: no quotes, no picture descriptions, no commands, no pasted text.
Voice notes count too, but only for wording and manner: their capitals and punctuation come from the speech recogniser."""
import re

VOICE = re.compile(r'"((?:(?!"\n\[User sent audio:).)*)"\n\[User sent audio:[^\]]*\]', re.S)       # how Hermes passes on a transcribed voice note
REPLY = re.compile(r'\A\[Replying to[^"\n]*"(.*?)"\]\s*\n\n?', re.S)
NOTE = re.compile(r"\n?\[(?:The user|User|System|Voice|Image|Note|IMPORTANT|Attached|File|Sticker|Location|Skill)\b", re.I)
DE = set("""ich du der die das und nicht ist mal auch mit für auf ein eine einen wie was kannst bitte dann noch schon aber wenn mir mich wir es im zu den dem von hat habe
hab ja nein ne jetzt warum wieso wo gibt sind bin mach macht heute morgen oder nur so doch alles gut danke er sie ihr sein sich als aus bei nach um wird
war sehr dich dir uns über haben muss will""".split())
EN = set("""the and you is are to of it that this with for can have what how please my me i'm don't not on be do i a we if but just like so yes no thanks why when
does should would could want need get make there now all your he she they was were his her at from by as an or will had has about them im dont thats its cant whats it's that's one some then than out up know""".split())
# the most frequent small words of eleven more languages, taken from Tatoeba, with and without accents: enough to tell a chat message's language
MORE = {lang: set(t.split()) for lang, t in {
"es": "no a de nos al ni o les él esa ese el los que qué las su más mas la es lo y me yo en muy tiene se estoy por eso hay tengo aquí aca acá quiero puedo fue esto pero está esta tan cómo como ahora soy un una con para mi te si sí ya porque cuando dale del",
"fr": "a de me se y ils ont fait bien elle sa son pas est vous à le tu ce les ne je nous une pour j'ai dans c'est suis plus au et ça ca faire mon avec tout moi des sur n'est était très qu'il un la en on du que qui mais oui t'as quoi pourquoi",
"it": "no a i al da gli e le mia o te lo non è che io sono per ha ho questo più si di molto cosa hai mio mai fare voglio perché perche sta ti così fatto della il la un una mi ma se come anche dove quando ci del ne adesso allora",
"pt": "no a na à esta te ser ter ela às ou não nao eu é o você voce vc um uma com em isso muito os fazer tem estou que meu mais para estava seu ao tenho são já vai quero vou bem quem pode de do da e me se como hoje tá pra por",
"nl": "we die er hier over mijn hij ze hebben worden ik het een niet dat zijn van heb heeft op is wat voor met aan naar te geen wil weet nog uit moet doen maar hoe waarom dit goed bij ga zo je en ook dan wel kan jij om of als de",
"pl": "i o a po nie się sie jest w że z na czy co jak mnie za tego jestem bardzo mam są do już juz ten był tak mogę moge ale kiedy dla być może moze proszę to ja tylko gdzie przez coś jeszcze",
"tr": "bir bu için icin çok cok onu ve bana kadar şey daha değil degil iyi ne mi mı mu ben sen var yok zaman neden beni hiç gerçekten biraz nasıl gibi önce şimdi simdi ama da de sonra tamam",
"sv": "jag är det inte att har på han här mig hon för med till vi och dig vad ett som av min du var vill hur så ska kan göra måste den en om ut när också men nu bara varför tack",
"id": "aku tidak yang dia saya ini itu kamu apa akan ada bisa dengan ke untuk kita sudah dari mereka suka lebih harus sangat dan dalam banyak jangan lagi juga gak nggak ga aja di mau kalau",
"ru": "что в ты это он мне с вы и меня мы она как его был бы они очень всё все из то по когда есть к нет ещё еще могу о почему если надо только на не я у а так да",
"uk": "що ти це ви мені він з ми мене вона у як дуже тобі я чому до був щоб є ще про вже би коли чи та тому від тут в і не на але так й"}.items()}
NAMES = dict(zip("en de es fr it pt nl pl tr sv id ru uk".split(), "English German Spanish French Italian Portuguese Dutch Polish Turkish Swedish Indonesian Russian Ukrainian".split()))
LETTERS = {"de": "äöüß", "es": "ñ¿¡áéíóú", "fr": "éèêàçùœâîôû", "pt": "ãõçáéíóúâêô", "it": "àèéìòù", "pl": "ąćęłńóśźż", "tr": "ığşçöü", "sv": "åäö"}


def _block(t):
    """end of the bracket block at the start of t, brackets inside counted, or 0"""
    depth = 0
    for i, c in enumerate(t):
        depth += (c == "[") - (c == "]")
        if depth == 0: return i + 1
    return 0


def own(raw):
    """incoming message -> (text, spoken?) or None"""
    if isinstance(raw, list): raw = "\n".join(p.get("text", "") for p in raw if isinstance(p, dict) and p.get("type") == "text")
    t = str(raw or "").replace("\r", "").strip()
    if not t or t[0] in "/<{(": return None
    t = REPLY.sub("", t).strip()
    if spoken := VOICE.findall(t): return _mine(" ".join(s.strip() for s in spoken), True)
    while NOTE.match(t):
        if not (end := _block(t)): return None
        t = t[end:].strip()
    if m := NOTE.search(t): t = t[:m.start()].strip()
    return _mine(t, False)


def _mine(t, spoken):
    if t.startswith(("/", "[", "<", "{", "|")) or "```" in t: return None
    t = "\n".join(x for x in t.split("\n") if not x.lstrip().startswith(">"))
    t = re.sub(r"[ \t]*(?:https?://|www\.)\S+", "", t).strip()
    n = len(re.findall(r"[^\W\d_]+", t))
    if not n or n > 120 or (n > 50 and t.count("\n") > 4): return None                    # long or in many lines: pasted, not typed
    if sum(c.isalpha() or c.isspace() for c in t) < .6 * len(t) and n > 3: return None     # code, tables, logs
    return t, spoken


def quoted(raw):
    """the message a person replied to with the quote function"""
    m = REPLY.match(raw.strip()) if isinstance(raw, str) else None
    return m[1] if m else ""


def language(t, usual=""):
    """en, de or one of the eleven others; `usual` while a message says too little"""
    t = t.lower().replace("’", "'")
    w, signs = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", t), set(t)
    hits = {lang: sum(x in some for x in w) + len(signs & set(LETTERS.get(lang, ""))) for lang, some in {"de": DE, "en": EN, **MORE}.items()}
    first, second = sorted(hits, key=lambda x: (-hits[x], x != usual))[:2]
    need = 1 if usual in ("", first) or {usual, first} == {"de", "en"} else 2          # one foreign word is no change of language
    return first if hits[first] >= hits[second] + need else usual
