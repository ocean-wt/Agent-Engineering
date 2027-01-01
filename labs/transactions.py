import sqlite3
from contextlib import closing


def setup(db):
    db.execute("CREATE TABLE drafts (task TEXT PRIMARY KEY NOT NULL, pages INTEGER NOT NULL)")
    db.execute("CREATE TABLE receipts (task TEXT PRIMARY KEY NOT NULL)")


def save(db, task, pages, fail=False):
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT pages FROM drafts WHERE task = ?", (task,)).fetchone()
        if row is not None:
            if row[0] != pages:
                raise ValueError("conflict")
            return "reused"
        db.execute("INSERT INTO drafts VALUES (?, ?)", (task, pages))
        if fail:
            raise RuntimeError("interrupted")
        db.execute("INSERT INTO receipts VALUES (?)", (task,))
        return "created"


def counts(db):
    drafts = db.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]
    receipts = db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    return drafts, receipts


if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as conn:
        setup(conn)
        try:
            save(conn, "T", 20, fail=True)
        except RuntimeError as error:
            print(error, counts(conn))
        for _ in range(2):
            print(save(conn, "T", 20), counts(conn))
