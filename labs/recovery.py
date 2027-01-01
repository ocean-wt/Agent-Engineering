"""一次本地事务同时保存草稿和完成状态。仅模拟进程退出。"""
import argparse
import os
import sqlite3
from pathlib import Path


def save(path, fault="none", task="report-01", pages=20):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=3, isolation_level=None)
    try:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, pages INTEGER NOT NULL, phase TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS drafts(
                job TEXT PRIMARY KEY, body TEXT NOT NULL);
        """)
        # 先独立提交输入，重启时拒绝同一任务号下悄悄变更输入。
        db.execute("INSERT OR IGNORE INTO jobs VALUES (?, ?, 'ready')", (task, pages))
        db.execute("BEGIN IMMEDIATE")
        original, phase = db.execute(
            "SELECT pages,phase FROM jobs WHERE id=?", (task,)).fetchone()
        if original != pages:
            raise ValueError("changed input")
        if phase == "ready":
            db.execute("INSERT INTO drafts VALUES (?, ?)", (task, f"pages={pages}"))
            if fault == "before":
                os._exit(21)  # 仅在独立实验进程中触发
            db.execute("UPDATE jobs SET phase='done' WHERE id=?", (task,))
        db.commit()
        if fault == "after":
            os._exit(22)
        body, = db.execute("SELECT body FROM drafts WHERE job=?", (task,)).fetchone()
        return ("created" if phase == "ready" else "reused", body)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fault", nargs="?", choices=("none", "before", "after"),
                        default="none")
    parser.add_argument("--db", default=".local/artifacts/report.sqlite")
    parser.add_argument("--task", default="report-01")
    args = parser.parse_args()
    print(*save(args.db, args.fault, args.task))
