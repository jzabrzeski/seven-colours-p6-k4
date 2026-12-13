from common import *
from more import extension
import inputs

assert sys.flags.optimize == 0
from functools import lru_cache

gen = "--generate" in sys.argv
if gen:
    from model_gen import sat
S = {} if gen else json.loads((P / "palettes.json").read_text())


def check(key, E, W, dom):
    dom = list(dom)
    if gen:
        pal = sat(E, dom, W, 7)
        if pal is None:
            return False
        S[key] = [pal[v] for v in dom]
    else:
        if key not in S:
            return False
    colors = dict(zip(dom, S[key]))
    assert len(S[key]) == len(dom)
    for i in dom:
        assert 0 < colors[i] < 128 and colors[i].bit_count() >= W[i]
        for j in dom:
            if j < i and E[i] & B(j):
                assert not colors[i] & colors[j]
    return True


T, U, D, M, W, A, C, req, h = init()
assert len(C) == 4
hard = []
for j, d in enumerate(C):
    if check("old" + str(j), A, W, bits(d)):
        continue
    for i in req:
        assert check(f"omit{j},{i}", A, W, bits(d & ~B(i))), (j, i)
    hard.append(j)
print("split:", hard, "required:", [T[i] for i in req], flush=True)
for e in range(32):
    cfg = extension(e)
    cnt = 0
    for j, (cg, cw, used, g, w, cl) in cfg.items():
        if j not in hard:
            continue
        if check(f"coarse{e},{j}", cg, cw, used):
            cnt += 1
            continue
        for k, c0 in enumerate(cl):
            assert check(f"fine{e},{j},{k}", g, w, bits(c0)), (e, j, k)
            cnt += 1
    if cfg:
        print("frame", e, "palettes", cnt, flush=True)
if gen:
    (P / "palettes.json").write_text(json.dumps(S, separators=(",", ":")))
print("OK", len(S), flush=True)
