import sqlite3
from contextlib import closing
from pathlib import Path


def record(path, task, seq, event):
    if type(seq) is not int or seq < 1:
        raise ValueError("invalid sequence")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            task TEXT NOT NULL, seq INTEGER NOT NULL,
            event TEXT NOT NULL, PRIMARY KEY(task, seq))""")
        db.execute("INSERT INTO events VALUES (?, ?, ?) ON CONFLICT(task, seq) DO NOTHING",
                   (task, seq, event))
        rows = db.execute("SELECT seq, event FROM events WHERE task=? ORDER BY seq",
                          (task,)).fetchall()
        if dict(rows)[seq] != event:
            raise ValueError("conflicting replay")
        prefix = []
        for number, value in rows:
            if number != len(prefix) + 1:
                break
            prefix.append(value)
        return prefix


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    Path(".local/tmp").mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=".local/tmp") as folder:
        path = Path(folder) / "events.sqlite"
        for seq, event in [(1, "start"), (3, "done"), (1, "start"), (2, "saved")]:
            print(seq, record(path, "r1", seq, event))
