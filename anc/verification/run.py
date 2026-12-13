"""Reproduce the finite verifications in a working copy of the archive."""

import argparse, tempfile, subprocess, sys, shutil
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without -O.")
source = Path(__file__).resolve().parent


def execute(*args, cwd=None):
    cmd = list(map(str, args))
    print(">", *cmd, flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def py(path, *args):
    script = root / path
    execute(sys.executable, script.name, *args, cwd=script.parent)


def basic():
    """Check the 61-vertex example, the catalogue and the Clebsch calculation."""
    py("example.py")
    for catalogue in root.rglob("*.g6"):
        assert (
            catalogue.read_bytes().splitlines()
            == (root / "core/test/critical80.g6").read_bytes().splitlines()
        ), catalogue
    py("core/test/census.py")
    exe = root / "separator"
    execute("c++", "-O3", "-std=c++17", "core/separator.cpp", "-o", exe, cwd=root)
    execute(exe)


def prime():
    """Enumerate the bases, then independently rescan their possible traces."""
    py("prime/check.py", "--audit")
    py("prime/direct.py")


def pair():
    """Verify the private pentagons and each change of base."""
    py("pentagons/verify.py", args.jobs)


def stable():
    """Regenerate all eight tables twice, comparing each with its archived copy."""
    for k, path in enumerate(["modules/stable_boundary", "checks/independent"]):
        out = root / ("verify_U" + str(k))
        py(path + "/verify.py", "--audit", "--out", out)
        ref = root / "modules/stable_boundary/results"
        files = sorted(ref.glob("*.tsv"))
        assert len(files) == 8
        for table in files:
            assert table.read_bytes() == (out / ("audit_" + table.name)).read_bytes(), table


def boundary():
    """Check the boundary obstruction and repeat it with the alternate predicates."""
    py("modules/boundary_bound/audit.py")
    py("checks/boundary/recheck.py", root / "modules/boundary_bound")


def six():
    """Check the six-chromatic interior, including both good-pair cases."""
    py("modules/D6_extra/many/verify.py", "--audit")
    py("modules/D6_extra/two/verify.py", "--audit", "--workers", args.jobs)
    py("modules/D6_good_pair/three_groups.py", "--audit")
    py("modules/D6_no_good_pair/validate.py", "--audit", "--labelled")


def early():
    """Replay the earlier reductions before the final palette calculation."""
    py("early/run.py", "--audit")


def five():
    """Regenerate both certificates for the five-chromatic interior."""
    for section, certificate in [
        ("02_blocks", "palettes_156.json"),
        ("04_supplement", "additional_palettes.json"),
    ]:
        path = "modules/D5/" + section
        output = root / certificate
        py(path + "/certificate.py", "--audit", "--json=" + str(output))
        assert output.read_bytes() == (root / path / certificate).read_bytes()


tasks = {
    func.__name__: func for func in (basic, prime, pair, stable, boundary, six, early, five)
}
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("tasks", nargs="*", help=", ".join(tasks))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "verify"
        shutil.copytree(
            source,
            root,
            ignore=shutil.ignore_patterns("*.so", "__pycache__", "*.pyc", "transcripts"),
        )
        for name in args.tasks or tasks:
            tasks[name]()
            print("PASS:", name, flush=True)
        print("All requested checks passed.")
