"""仅执行仓库写死的可信教学程序。临时目录不构成安全边界。"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PROGRAM = """import pathlib, sys, time
if sys.argv[1] == "slow":
    time.sleep(5)
if sys.argv[1] == "fail":
    sys.exit(7)
print(pathlib.Path("input.txt").read_text(encoding="utf8").upper())
"""


def render(mode="normal", root=".local/tmp", timeout=2, *, text="pages=20"):
    if mode not in ("normal", "slow", "fail"):
        raise ValueError("unknown job")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as work:
        Path(work, "input.txt").write_text(text, encoding="utf8")
        env = {"TEMP": work, "TMP": work, "TMPDIR": work}
        if os.name == "nt":
            env["SystemRoot"] = os.environ["SystemRoot"]
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-S", "-c", PROGRAM, mode],
                cwd=work, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "timeout"
        if result.returncode:
            return f"exit={result.returncode}"
        return result.stdout.strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="normal",
                        choices=("normal", "slow", "fail"))
    print(render(parser.parse_args().mode))
