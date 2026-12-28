"""What Carbon Twin remembers: one SQLite file in Hermes' own data folder. Nothing else is written, nothing leaves the machine."""
import hashlib
import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

KEEP = 20000                        # messages per person; of older ones only the counts stay
TABLES = """
create table if not exists said(id integer primary key, who text, ts real, lang text, voice int default 0, text text, before text, average text, other text, round int default 0, guess text, heard real, telling real);
create index if not exists said_who on said(who, id);
create table if not exists round(id integer primary key, who text, ts real, day text, n int, likeness real, news text default '{}');
create table if not exists voice(who text, lang text, until int, state text, weights blob, force blob, counts blob, moves text, primary key(who, lang));
create table if not exists idea(id integer primary key, who text, ts real, text text, state text default 'sealed', met text default '', met_at real);
create table if not exists pair(id integer primary key, who text, lang text, ts real, own text, formal text);
create index if not exists pair_who on pair(who, lang, ts);
create table if not exists setting(who text, key text, value text, primary key(who, key));
"""


def person(platform, sender):
    """the key of a person: no phone number and no name in the file"""
    return hashlib.sha256(f"{platform}:{sender or 'local'}".encode()).hexdigest()[:12]


class Store:
    def __init__(self, path):
        self.path, self.lock = Path(path), threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as c:
            c.executescript(TABLES)
            if "guess" not in {r[1] for r in c.execute("pragma table_info(said)")}:        # a file of version 0.3: the messages stay, everything else is counted anew
                for new in ("guess text", "heard real", "telling real"): c.execute(f"alter table said add column {new}")
                c.execute("update said set other=null, average=null, round=0 where round>0"); c.execute("update said set round=-1 where id not in (select id from (select id, row_number() over (partition by who order by ts desc, id desc) k from said) where k<=30)"); c.execute("delete from round"); c.execute("drop table if exists trait")
                c.execute("delete from setting where key='past' and who in (select who from setting where key='import' and value='true')")      # who has allowed the archive: this time all of it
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
        if i % 100 == 0: self.do("delete from said where who=? and id not in (select id from said where who=? order by ts desc, id desc limit ?)", who, who, KEEP)
        return i

    def said(self, who, lang=None, voice=None, limit=400):
        """newest last"""
        q, a = "select * from said where who=?", [who]
        if lang is not None: q += " and lang=?"; a.append(lang)
        if voice is not None: q += " and voice=?"; a.append(int(voice))
        return self.rows(q + " order by ts desc, id desc limit ?", *a, limit)[::-1]

    def count(self, who): return self.rows("select count(*) n from said where who=?", who)[0]["n"]

    def counted(self, who, lang):
        """-> (state of voice.py, state of moves.py, the last message that is in them)"""
        r = self.rows("select * from voice where who=? and lang=?", who, lang)
        return ((json.loads(r[0]["state"]), r[0]["weights"], r[0]["force"], r[0]["counts"]), json.loads(r[0]["moves"]), r[0]["until"]) if r else (None, None, 0)

    def keep(self, who, lang, voice, moves, until):
        state, weights, force, counts = voice.state()
        self.do("insert or replace into voice values(?,?,?,?,?,?,?,?)", who, lang, until, json.dumps(state), weights, force, counts, json.dumps([moves.n, moves.sums]))

    def heard(self, values):
        """[(how much it sounded like them before it was learned from, number)]"""
        with self.db() as c: c.executemany("update said set heard=? where id=?", values)

    def fresh(self, who, limit=None):
        return self.rows("select * from said where who=? and round=0 order by ts, id" + (f" limit {int(limit)}" if limit else ""), who)

    # what happened when the chat was quiet
    def rounds(self, who, limit=30): return self.rows("select * from round where who=? order by id desc limit ?", who, limit)

    # pairs: what the person wrote, and how an assistant would say it (formal: null = still to do, '' = not usable)
    def pairs(self, who, lang, limit): return [(r["formal"], r["own"]) for r in self.rows("select own, formal from pair where who=? and lang=? and formal<>'' order by ts desc, id desc limit ?", who, lang, limit)[::-1]]
    def paired(self, who, lang=None): return self.rows("select count(*) n from pair where who=? and formal<>''" + (" and lang=?" if lang else ""), who, *([lang] if lang else []))[0]["n"]
    def unpaired(self, who, limit=1000000): return self.rows("select * from pair where who=? and formal is null order by ts desc, id desc limit ?", who, limit)

    # settings
    def get(self, who, key, default=None):
        r = self.rows("select value from setting where who=? and key=?", who, key)
        return json.loads(r[0]["value"]) if r else default

    def set(self, who, key, value): self.do("insert or replace into setting values(?,?,?)", who, key, json.dumps(value))

    def wipe(self, who):
        with self.db() as c:
            for t in ("said", "round", "voice", "idea", "pair", "setting"): c.execute(f"delete from {t} where who=?", (who,))
        with self.db() as c: c.execute("vacuum")
