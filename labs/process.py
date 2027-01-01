import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

WRITER = """from pathlib import Path
import sys
pages = 12 + 8
if sys.argv[1] == "save":
    Path("draft.txt").write_text(str(pages), encoding="utf8")
print(pages)
"""


def experiment(mode):
    if mode not in ("save", "memory"):
        raise ValueError("unknown mode")
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        child = subprocess.run(
            [sys.executable, "-B", "-c", WRITER, mode],
            cwd=folder, text=True, capture_output=True, timeout=10, check=True)
        file = Path(folder) / "draft.txt"
        saved = file.read_text(encoding="utf8") if file.exists() else None
        return child.stdout.strip(), saved


if __name__ == "__main__":
    for mode in ("memory", "save"):
        print(mode, experiment(mode))
