#!/usr/bin/env python3
from pathlib import Path
from tempfile import TemporaryDirectory
import os, subprocess, sys

p = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(p / "clebsch.py")], check=True)
with TemporaryDirectory() as td:
    target = str(Path(td) / "verify")
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-std=c++17",
            "-O3",
            str(p / "verifier.cpp"),
            "-o",
            target,
        ],
        check=True,
    )
    subprocess.run([target, *sys.argv[1:]], check=True)
print("OK", flush=True)
