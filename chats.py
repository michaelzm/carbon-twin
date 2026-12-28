"""Reads WhatsApp exports (.txt or .zip, iPhone or Android, German or English): only the person's own messages, everything others wrote is dropped at once."""
import re
import time
import zipfile
from datetime import datetime
from pathlib import Path

LINE = re.compile(r"^[\u200e\u200f\u202a-\u202e\ufeff]*\[?(\d{1,4})([./-])(\d{1,2})\2(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?[\s\u202f\u00a0]*([AaPp]\.?[Mm]\.?)?\]?(?:\s+-)?\s(.*)$")
MARKS = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
EDITED = re.compile(r"\s*<(?:diese nachricht wurde bearbeitet|this message was edited)\.?>\s*$", re.I)
NOTICE = re.compile(r"^(?:<?(?:medien ausgeschlossen|media omitted|medien weggelassen)>?|null|(?:.*• .*)?(?:bild|foto|audio|video|gif|sticker|dokument|kontaktkarte|videonotiz|sprachnachricht) (?:weggelassen|ausgelassen|nicht verfügbar)|(?:.*• .*)?(?:image|photo|audio|video|gif|sticker|document|contact card|video note|voice message) omitted|"
                    r"(?:du hast )?diese nachricht (?:wurde )?gelöscht\.?|you deleted this message\.?|this message was deleted\.?|(?:verpasster |stiller )?(?:sprach|video)anruf.*|(?:missed |silenced )?(?:voice|video) call.*|(?:keine antwort|no answer|tippe zum zurückrufen|tap to call back).*|.*\((?:datei angehängt|file attached)\).*|<(?:anhang|attached): .*>.*|"
                    r"(?:live-?standort|live location|standort|location)\b.*|(?:umfrage|poll|event|veranstaltung):.*|nachrichten und anrufe sind ende-zu-ende.*|messages and calls are end-to-end.*|.*(?:einmalansicht|view once).*|warte auf diese nachricht.*|waiting for this message.*|(?:du hast|you) .{0,40}(?:sicherheitsnummer|security code).*)$", re.I | re.S)
# never kept, not even on this machine: links, mail addresses, long numbers, bank accounts, streets with a number, anything about passwords and codes
SECRET = re.compile(r"https?://|www\.|\S+@\S+\.\w|(?:\d[\s/-]?){6,}|\b[A-Z]{2}\d{2}[\s\dA-Z]{10,}|\w+(?:stra(?:ß|ss)e|str\.|weg|gasse|allee|platz)\s+\d|\b\d+\s+\w+\s+(?:street|st\.|road|rd\.|avenue|ave|lane|drive)\b|"
                    r"passwor[dt]|kennwort|\b(?:pw|pwd|pin|puk|tan|otp|iban|bic|cvv|token|login\w*|api[- ]?key|code)\b", re.I)


def _text(path):
    raw = Path(path).read_bytes()
    if raw[:2] == b"PK":
        with zipfile.ZipFile(path) as z:
            inside = [i for i in z.infolist() if i.filename.lower().endswith(".txt") and i.file_size < 300_000_000]
            if not inside: return ""
            raw = z.read(max(inside, key=lambda i: i.file_size))
    return raw.decode("utf-8", "replace")


def messages(path):
    """-> [(time, sender, text)]. Lines without a date belong to the message above; notices of WhatsApp have no sender and are left out"""
    rows, now = [], None
    for line in _text(path).replace("\r\n", "\n").split("\n"):
        if m := LINE.match(line):
            sender, sep, text = MARKS.sub("", m[9]).partition(": ")
            now = [m.groups()[:8], sender.strip() if sep else None, text if sep else ""]
            rows.append(now)
        elif now: now[2] += "\n" + line
    if not rows: return []
    a, c = [int(r[0][0]) for r in rows], [int(r[0][2]) for r in rows]
    order = "ymd" if max(a) > 31 else "dmy" if rows[0][0][1] == "." or max(a) > 12 else "mdy" if max(c) > 12 or any(r[0][7] for r in rows) else "dmy"
    out = []
    for g, sender, text in rows:
        if sender is None: continue
        x, y, z, hour = int(g[0]), int(g[2]), int(g[3]), int(g[4])
        year, month, day = {"ymd": (x, y, z), "dmy": (z, y, x), "mdy": (z, x, y)}[order]
        if g[7]: hour = hour % 12 + (12 if g[7][0] in "pP" else 0)
        try: at = datetime(year + (2000 if year < 100 else 0), month, day, hour, int(g[5]), int(g[6] or 0))
        except ValueError: continue
        out.append((time.mktime(at.timetuple()), sender, EDITED.sub("", MARKS.sub("", text)).strip()))
    return out


def files(folder): return sorted(p for p in Path(folder).glob("*") if p.suffix.lower() in (".txt", ".zip")) if Path(folder).is_dir() else []


def mine(folder, name="", pause=180):
    """-> (what the person sent, [(time, text with one line per message)] oldest first; the senders to choose from if it isn't clear who they are).
    Messages sent in one go, with nobody in between, belong together"""
    chats = [c for f in files(folder) if (c := messages(f))]
    senders = [{s for _, s, _ in c} for c in chats]
    everyone = sorted(set().union(*senders)) if senders else []
    if name: me = [s for s in everyone if s.lower() == name.lower()] or [s for s in everyone if name.lower() in s.lower()]
    else: me = sorted(set.intersection(*senders)) if len(senders) > 1 else []                      # whoever writes in every chat
    if len(me) != 1: return [], (me or everyone)[:12]
    out = []
    for chat in chats:
        last = None
        for at, sender, text in chat:
            if sender != me[0] or not text or NOTICE.match(text) or SECRET.search(text): last = None; continue
            text = re.sub(r"\s*\n\s*", "\n", text)
            if last is not None and 0 <= at - last <= pause: out[-1] = (out[-1][0], out[-1][1] + "\n" + text)
            else: out.append((at, text))
            last = at
    return sorted(out), []
