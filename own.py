"""Which part of an incoming message are the person's own words? Only that may be learned from: no quotes, no picture descriptions, no commands, no pasted text.
Voice notes count too, but only for wording and manner: their capitals and punctuation come from the speech recogniser."""
import re

VOICE = re.compile(r'"((?:(?!"\n\[User sent audio:).)*)"\n\[User sent audio:[^\]]*\]', re.S)       # how Hermes passes on a transcribed voice note
REPLY = re.compile(r'\A\[Replying to[^"\n]*"(.*?)"\]\s*\n\n?', re.S)
NOTE = re.compile(r"\n?\[(?:The user|User|System|Voice|Image|Note|IMPORTANT|Attached|File|Sticker|Location|Skill)\b", re.I)
DE = set("""ich du der die das und nicht ist mal auch mit für auf ein eine einen wie was kannst bitte dann noch schon aber wenn mir mich wir es im zu den dem von hat habe
hab ja nein ne jetzt warum wieso wo gibt sind bin mach macht heute morgen oder nur so doch alles gut danke""".split())
EN = set("""the and you is are to of it that this with for can have what how please my me i'm don't not on be do i a we if but just like so yes no ok thanks why when
does should would could want need get make there now all your""".split())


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
    w = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", t.lower().replace("’", "'"))
    de, en = sum(x in DE for x in w) + 2 * bool(re.search("[äöüß]", t.lower())), sum(x in EN for x in w)
    return "de" if de > en else "en" if en > de else usual
