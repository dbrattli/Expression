"""Check the project and ensure invalid public API usage remains rejected."""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    """Run positive checks and compare negative diagnostics to marked lines."""
    root = Path(__file__).resolve().parent.parent
    pyrefly = shutil.which("pyrefly")
    if pyrefly is None:
        raise SystemExit("Pyrefly is required; run `just install` or use the pre-commit hook.")
    positive = subprocess.run([pyrefly, "check", "--config", str(root / "pyrefly.toml")], cwd=root, check=False)
    if positive.returncode:
        return positive.returncode
    fixture = root / "typing_tests" / "negative.py"
    expected = {number for number, line in enumerate(fixture.read_text().splitlines(), 1) if "# type-error" in line}
    negative = subprocess.run(
        [pyrefly, "check", "--config", str(fixture.parent / "pyrefly.toml"), "--output-format", "json"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        report = json.loads(negative.stdout)
    except json.JSONDecodeError:
        sys.stderr.write(negative.stdout + negative.stderr)
        return 1
    errors = [item for item in report["errors"] if item["severity"] == "error"]
    actual = {item["line"] for item in errors if (root / item["path"]).resolve() == fixture}
    unexpected_files = {item["path"] for item in errors if (root / item["path"]).resolve() != fixture}
    if actual != expected or unexpected_files or negative.returncode != 1:
        sys.stderr.write(negative.stdout + negative.stderr)
        sys.stderr.write(f"Missing rejection lines: {sorted(expected - actual)}\n")
        sys.stderr.write(f"Unexpected rejection lines: {sorted(actual - expected)}\n")
        return 1
    sys.stdout.write(f"Verified {len(expected)} invalid consumer expressions are rejected.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
