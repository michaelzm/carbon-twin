"""First start: the person's older messages from Hermes' own archive, read through the documented storage interface. Read-only, on this machine, once."""


def past(platform, sender, limit=700, sessions=500):
    """-> [(time, text, the assistant's message before it)], oldest first; [] if this Hermes has no such interface"""
    try:
        from persistence.conversation.messages import ConversationRequest
        from persistence.conversation.sessions import SessionQuery, SessionWindow
        from persistence_assembly import open_persistence_reader, profile_scope
    except ImportError:
        return []
    out = []
    with open_persistence_reader(profile_scope().profile_dir) as store:
        found = store.sessions.list_sessions(SessionQuery(sources=(platform,), include_archived=True, include_hidden=True), SessionWindow(limit=sessions))
        rows = [e.as_list_row() for e in found]
        rows = [r for r in rows if str(r.get("user_id") or "") == str(sender or "") and (r.get("chat_type") or "dm") == "dm"]
        for r in sorted(rows, key=lambda r: float(r.get("started_at") or 0), reverse=True):
            before, mine = "", []
            for m in store.messages.read_conversation(r["id"], ConversationRequest(include_lineage=True)):
                m = m.as_openai_message()
                text, meta = m.get("content"), m.get("display_metadata") or {}
                if m.get("role") == "assistant" and isinstance(text, str) and text.strip(): before = text
                elif m.get("role") == "user" and not m.get("display_kind"):
                    mine.append((float(m.get("timestamp") or r.get("started_at") or 0) + len(mine) / 1e3, meta.get("typed_ask") or text, before)); before = ""
            out = mine + out
            if len(out) >= limit: break
    return sorted(out, key=lambda x: x[0])[-limit:]
