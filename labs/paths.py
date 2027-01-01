import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

READER = """from pathlib import Path
target = Path("draft.txt")
print(target.read_text(encoding="utf8") if target.is_file() else "missing")
"""


def compare(second=True):
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        base = Path(folder).resolve()
        script = base / "reader.py"
        script.write_text(READER, encoding="utf8")
        results = []
        for name, text in [("a", "12"), ("b", "8")]:
            work = base / name
            work.mkdir()
            if name == "a" or second:
                (work / "draft.txt").write_text(text, encoding="utf8")
            result = subprocess.run(
                [sys.executable, "-B", str(script)], cwd=work,
                text=True, capture_output=True, check=True, timeout=10)
            results.append(result.stdout.strip())
        return results


if __name__ == "__main__":
    print(compare())
    print(compare(second=False))
