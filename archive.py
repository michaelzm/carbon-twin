"""A head start from older chats, read through Hermes' own session reader. Read-only, on this machine, once.
The archive does not say who wrote a message. So this only runs after the person has confirmed that nobody else writes with the agent there."""
import shutil
from pathlib import Path


def reader(sessions):
    def past(platform, sender="", limit=20000, most=5000):
        """-> [(time, text, the assistant's message before it)], oldest first"""
        out, at = [], 0
        while at < most and len(out) < limit:
            found = sessions.list(limit=100, offset=at, sources=(platform,), include_archived=True, include_hidden=True)
            for s in found:
                if len(out) < limit: out += chat(s.session_id)
            if len(found) < 100: break
            at += 100
        return sorted(out, key=lambda x: x[0])[-limit:]

    def chat(session):
        before, mine = "", []
        for m in sessions.transcript(session):
            if m.role == "assistant" and m.text.strip(): before = m.text
            elif m.role == "user" and m.text.strip():
                mine.append((float(m.timestamp or 0) + len(mine) / 1e3, m.text, before)); before = ""
        return mine
    return past


def move(old, new):
    """what an earlier version of Carbon Twin has learned moves along to the folder of the SDK"""
    old, new = Path(old), Path(new)
    if (old / "twin.db").is_file() and not (new / "twin.db").exists():
        new.mkdir(parents=True, exist_ok=True)
        for name in ("twin.db-wal", "twin.db-shm", "twin.db"):
            if (old / name).exists(): shutil.move(old / name, new / name)
