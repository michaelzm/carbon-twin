"""What Carbon Twin remembers: one SQLite file in Hermes' own data folder. Nothing else is written, nothing leaves the machine."""
import hashlib
import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

KEEP = 800                          # messages per person; older ones are deleted
TABLES = """
create table if not exists said(id integer primary key, who text, ts real, lang text, voice int default 0, text text, before text, average text, other text, round int default 0);
create index if not exists said_who on said(who, id);
create table if not exists trait(id integer primary key, who text, text text, reply text default '', state text default 'new', points real default 0, born int default 0,
  won int default 0, lost int default 0, days text default '[]', left_at real);
create table if not exists round(id integer primary key, who text, ts real, day text, n int, likeness real, news text default '{}');
create table if not exists setting(who text, key text, value text, primary key(who, key));
"""


def person(platform, sender):
    """the key of a person: no phone number and no name in the file"""
    return hashlib.sha256(f"{platform}:{sender or 'local'}".encode()).hexdigest()[:12]


class Store:
    def __init__(self, path):
        self.path, self.lock = Path(path), threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as c: c.executescript(TABLES)
        self.path.chmod(0o600)

    @contextmanager
    def db(self):
        with self.lock:
            c = sqlite3.connect(self.path, timeout=10)
            c.row_factory = sqlite3.Row
            try:
                c.execute("pragma secure_delete=on")
                yield c
                c.commit()
            finally: c.close()

    def rows(self, sql, *a):
        with self.db() as c: return [dict(r) for r in c.execute(sql, a)]

    def do(self, sql, *a):
        with self.db() as c: return c.execute(sql, a).lastrowid

    # messages
    def add(self, who, text, lang="", voice=False, before="", ts=None):
        i = self.do("insert into said(who,ts,lang,voice,text,before) values(?,?,?,?,?,?)", who, ts or time.time(), lang, int(voice), text, before)
        self.do("delete from said where who=? and id<=(select max(id) from said where who=?)-?", who, who, KEEP)
        return i

    def said(self, who, lang=None, voice=None, learned=False, limit=400):
        """newest last"""
        q, a = "select * from said where who=?", [who]
        if lang is not None: q += " and lang=?"; a.append(lang)
        if voice is not None: q += " and voice=?"; a.append(int(voice))
        if learned: q += " and round>0"
        return self.rows(q + " order by id desc limit ?", *a, limit)[::-1]

    def fresh(self, who, limit=None):
        return self.rows("select * from said where who=? and round=0 order by id" + (f" limit {int(limit)}" if limit else ""), who)

    # traits
    def traits(self, who, *states):
        return self.rows(f"select * from trait where who=? and state in ({','.join('?' * len(states))}) order by points desc, id", who, *states)

    def rounds(self, who, limit=30): return self.rows("select * from round where who=? order by id desc limit ?", who, limit)

    # settings
    def get(self, who, key, default=None):
        r = self.rows("select value from setting where who=? and key=?", who, key)
        return json.loads(r[0]["value"]) if r else default

    def set(self, who, key, value): self.do("insert or replace into setting values(?,?,?)", who, key, json.dumps(value))

    def wipe(self, who):
        with self.db() as c:
            for t in ("said", "trait", "round", "setting"): c.execute(f"delete from {t} where who=?", (who,))
        with self.db() as c: c.execute("vacuum")
