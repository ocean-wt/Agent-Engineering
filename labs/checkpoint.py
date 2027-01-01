import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS job(
            id INTEGER PRIMARY KEY, epoch INTEGER, until_ms INTEGER,
            step INTEGER, pages INTEGER)""")
        db.execute("INSERT OR IGNORE INTO job VALUES(1, 0, 0, 0, 0)")
    return db


def take(db, now):
    with db:
        changed = db.execute("""UPDATE job SET epoch=epoch+1, until_ms=?
            WHERE id=1 AND until_ms<=? AND step<2""", (now + 10, now))
        if changed.rowcount == 0:
            return None
        return db.execute("SELECT epoch, step FROM job WHERE id=1").fetchone()


def advance(db, ticket, now, pages):
    epoch, step = ticket
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    with db:
        changed = db.execute("""UPDATE job SET step=step+1, pages=pages+?
            WHERE id=1 AND epoch=? AND step=? AND step<2 AND until_ms>?""",
            (pages, epoch, step, now))
        return changed.rowcount == 1


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "work.db"
        with closing(connect(path)) as a:
            first = take(a, 0)
            print(first, advance(a, first, 3, 12))
            with closing(connect(path)) as b:
                second = take(b, 10)
                print(second, advance(a, (first[0], 1), 11, 8))
                print(advance(b, second, 12, 8), advance(b, second, 13, 8))
                print(b.execute("SELECT step, pages FROM job").fetchone())
