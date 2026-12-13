"""Run all boundary certificates in order (Python 3.10+ and C++17).

The Polish status lines are part of the archived transcript. The alternate
checker compares that transcript line by line, including these messages.
"""

from pathlib import Path
import subprocess, sys, time

if not __debug__:
    raise SystemExit("Uruchomić bez -O.")
R = Path(__file__).resolve().parent
commands = """01_palettes/reproduce.py
05_reduction_to_24/check77.py 01_palettes
07_extra_base_7/main.py
08_base_8/validate.py 01_palettes
09_base_11/proof.py --base=01_palettes
10_thresholds_and_neighbourhoods/check_thresholds.py
11_mixed_palette/check_mixed.py 01_palettes
12_base_2/validate.py 01_palettes
13_base_6/condition.py --base=01_palettes
13_base_6/split.py --base=01_palettes
13_base_6/six.py --base=01_palettes
13_base_6/full43.py --base=01_palettes
14_wheel/obstruction_D.py 01_palettes
14_wheel/five.py 01_palettes
14_wheel/four.py 01_palettes
16_distinguishing/check0.py 01_palettes
17_trace12/check_k12.py 01_palettes
18_trace32/check32.py 01_palettes
19_bipartite/validate.py 01_palettes
15_overlapping_traces/stage1.py 01_palettes
15_overlapping_traces/finish.py 01_palettes
covers.py"""
for command in commands.splitlines():
    print("\n>>>", command, "--audit", flush=True)
    subprocess.run([sys.executable, *command.split(), "--audit"], cwd=R, check=True)
print("Wszystkie wskazane testy ukończone.")
