"""Re-run the complete boundary audit with different graph predicates.
Usage: python3 recheck.py path/to/boundary_bound
The masks, case analysis and certificate readers are shared with the
original run. Only the graph predicates are changed. Nothing is written
inside the supplied directory.
"""

from pathlib import Path
import tempfile, subprocess, sys, shutil

if not __debug__:
    raise RuntimeError("Run without -O.")
here = Path(__file__).resolve().parent
src = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else here.parents[1] / "modules" / "boundary_bound"
)
with tempfile.TemporaryDirectory() as t:
    dst = Path(t) / "check"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.so", "__pycache__"))
    a = dst / "01_palettes"
    b = dst / "07_extra_base_7" / "support"
    for f in b.iterdir():
        if f.is_file() and f.name in [
            "covers.json",
            "types.json",
            "outside.json",
            "critical80.g6",
        ]:
            assert f.read_bytes() == (a / f.name).read_bytes()
    for folder in a, b:
        shutil.copyfile(here / "alternate.cpp", folder / "graph.cpp")
        target = folder / "verify.py"
        # Graph::core in alternate.cpp also checks the good-pair conditions.
        # Bypass the original Python law in the temporary copy so that it
        # cannot mask a disagreement between the two implementations.
        source = target.read_text()
        original_test = "return c.ok(g, M) and law(g, M)"
        assert original_test in source
        target.write_text(source.replace(original_test, "return c.ok(g, M)"))
    result = subprocess.check_output([sys.executable, "audit.py"], cwd=dst)
    sys.stdout.buffer.write(result)
    assert result.splitlines() == (src / "transcript.txt").read_bytes().splitlines()
    print("All checks passed; same transcript.")
