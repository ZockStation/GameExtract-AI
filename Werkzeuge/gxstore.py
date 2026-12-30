"""SQLite policy for local GameExtract state only."""
import sqlite3,time,os,contextlib,random
from pathlib import Path
class Blocked(RuntimeError):pass
def signal(msg):
    p=os.getenv('GX_DB_STOP')
    if p:Path(p).write_text(msg,encoding='utf8')
def busy(e):
    return getattr(e,'sqlite_errorcode',0)&255 in (5,6) or 'locked' in str(e).lower()
def retry(fn):
    for i in range(5):
        try:return fn()
        except sqlite3.OperationalError as e:
            if not busy(e):raise
            if i==4:
                msg='GX_DB_STOP: SQLite nach 5 Versuchen gesperrt. Auftrag gestoppt.'
                signal(msg);raise Blocked(msg) from e
            time.sleep(.04*2**i+random.random()*.04)
def connect(p):
    db=sqlite3.connect(p,timeout=.35,isolation_level=None)
    try:
        if retry(lambda:db.execute('pragma journal_mode=WAL').fetchone()[0])!='wal':raise RuntimeError('WAL nicht verfügbar')
        db.execute('pragma synchronous=FULL')
        return db
    except BaseException:db.close();raise
@contextlib.contextmanager
def write(db):
    if db.in_transaction:raise RuntimeError('Nicht abgeschlossene Transaktion')
    retry(lambda:db.execute('BEGIN IMMEDIATE'))
    try:
        yield
        retry(db.commit)
    except BaseException:
        db.rollback()
        raise
