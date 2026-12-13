"""Verify the archive, then run the same checks as the paper's source package."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

ARCHIVE = Path(__file__).resolve().parent / "anc" / "verification"


def check_environment():
    if sys.version_info < (3, 10):
        sys.exit("Please use Python 3.10 or later.")
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE", "0") not in ("", "0"):
        sys.exit("The checks use assertions. Unset PYTHONOPTIMIZE and omit -O and -OO.")
    if sys.platform != "linux" or sys.maxsize < 2**32:
        sys.exit("Use 64-bit Linux, or the Docker command in README.md.")
    for name in ("g++", "c++"):
        if not shutil.which(name):
            sys.exit(f"Missing {name}. Install a C++17 compiler available as g++ and c++.")


def check_files():
    # The manifest uses paths relative to the paper's verification directory.
    lines = (ARCHIVE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    if not lines:
        sys.exit("The checksum list is empty.")
    for line in lines:
        expected, filename = line.split(maxsplit=1)
        actual = hashlib.sha256((ARCHIVE / filename).read_bytes()).hexdigest()
        if actual != expected:
            sys.exit(f"SHA-256 mismatch: {filename}. Check the downloaded copy.")
    print(f"SHA-256: {len(lines)} files checked.", flush=True)


def main():
    arguments = sys.argv[1:]
    if not any(flag in arguments for flag in ("-h", "--help")):
        check_environment()
        try:
            check_files()
        except OSError as error:
            sys.exit(f"Cannot read the verification package: {error}")

    # The archived driver alone defines the tasks, their order and the tests.
    return subprocess.call([sys.executable, "run.py", *arguments], cwd=ARCHIVE)


if __name__ == "__main__":
    sys.exit(main())
