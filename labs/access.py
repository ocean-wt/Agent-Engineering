from pathlib import Path
from tempfile import TemporaryDirectory


ALLOWED = {("read", "input"), ("write", "preview")}


def run(steps):
    root = Path(".local/tmp")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        source = Path(folder) / "report.txt"
        output = Path(folder) / "preview.txt"
        source.write_text("pages=20", encoding="utf8")
        text = None
        events = []
        for action, target in steps:
            if (action, target) not in ALLOWED:
                events.append("denied")
                break
            if action == "read":
                text = source.read_text(encoding="utf8")
                events.append("read")
            elif text is None:
                events.append("missing input")
                break
            else:
                output.write_text(text.upper(), encoding="utf8")
                events.append("written")
        preview = output.read_text(encoding="utf8") if output.exists() else None
        return events, source.read_text(encoding="utf8"), preview


if __name__ == "__main__":
    read = ("read", "input")
    for step in (("write", "preview"), ("write", "input"), ("connect", "web")):
        print(run([read, step]))
