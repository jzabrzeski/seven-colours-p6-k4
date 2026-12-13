from pathlib import Path
import tempfile, subprocess, sys, shutil, json

assert sys.flags.optimize == 0
R = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(R / "census.py"), *sys.argv[1:]], check=True, cwd=R)
with tempfile.TemporaryDirectory() as t:
    p = Path(t)
    for s in (
        "graph.cpp",
        "validate.py",
        "verify.py",
        "extra.py",
        "traces.py",
        "critical80.g6",
    ):
        shutil.copyfile(R / s, p / s)
    for name, target in [
        ("verify.py", "covers.json"),
        ("extra.py", "outside.json"),
        ("traces.py", "types.json"),
    ]:
        args = [sys.executable, str(p / name)] + (
            ["--audit"] if "--audit" in sys.argv else []
        )
        subprocess.run(args, cwd=p, check=True, stdout=subprocess.DEVNULL)
        assert json.loads((p / target).read_text()) == json.loads(
            (R / target).read_text()
        ), target
    subprocess.run([sys.executable, str(R / "check.py"), *sys.argv[1:]], check=True, cwd=R)
