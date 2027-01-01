import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def demo():
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0")

        def git(*args):
            cmd = ["git", "-c", "user.name=Learner", "-c",
                   "user.email=learner@example.invalid", *args]
            return subprocess.run(cmd, cwd=folder, env=env, check=True,
                                  capture_output=True, timeout=30).stdout.decode().strip()

        git("init", "-b", "main")
        note = Path(folder) / "report.txt"
        note.write_text("base", encoding="utf8")
        git("add", "report.txt")
        git("commit", "-m", "base")
        for branch, text in [("engine", "read"), ("platform", "save")]:
            git("switch", "-c", branch, "main")
            note.write_text(text, encoding="utf8")
            git("add", "report.txt")
            git("commit", "-m", text)
        return {b: git("show", b + ":report.txt")
                for b in ("main", "engine", "platform")}


if __name__ == "__main__":
    print(demo())
