import ctypes as C
import re
from itertools import combinations

lib = C.CDLL("libz3.so.4")


def fn(name, result, *args):
    f = getattr(lib, name)
    f.restype = result
    f.argtypes = args
    return f


p = C.c_void_p
mkcfg = fn("Z3_mk_config", p)
context = fn("Z3_mk_context", p, p)
delctx = fn("Z3_del_context", None, p)
delcfg = fn("Z3_del_config", None, p)
value = fn("Z3_eval_smtlib2_string", C.c_char_p, p, C.c_char_p)


def sat(G, ix, W, k):
    ctx = context(conf := mkcfg())
    delcfg(conf)
    q = ["(set-option :timeout 5000) (set-logic QF_FD)"]
    for v in ix:
        q.extend("(declare-const x%d_%d Bool)" % (v, c) for c in range(k))
        q.append(
            "(assert ((_ at-least %d) %s))"
            % (W[v], " ".join("x%d_%d" % (v, c) for c in range(k)))
        )
    for i, v in enumerate(ix):
        for u in ix[:i]:
            if G[v] & (1 << u):
                q.extend(
                    "(assert (or (not x%d_%d) (not x%d_%d)))" % (v, c, u, c)
                    for c in range(k)
                )
    # symmetry break on greedy maximum full weight clique:
    a = set(ix)
    cl = []
    while a:
        i = max(a, key=lambda j: (W[j], sum(bool((1 << l) & G[j]) for l in a)))
        cl.append(i)
        a = {l for l in a if l != i and ((1 << l) & G[i])}
    t = 0
    for v in cl:
        for _ in range(W[v]):
            if t == k:
                delctx(ctx)
                return None
            q.append("(assert x%d_%d)" % (v, t))
            t += 1
    q.append("(check-sat)")
    r = value(ctx, " ".join(q).encode()).decode()
    if r not in ["sat\n", "unsat\n", "unknown\n"]:
        raise Exception(r)
    sol = None
    if r == "sat\n":
        syms = " ".join("x%d_%d" % (v, c) for v in ix for c in range(k))
        out = value(ctx, ("(get-value (" + syms + "))").encode()).decode()
        sol = {v: 0 for v in ix}
        for tag, c0, b in re.findall(r"\(x(\d+)_(\d+) (true|false)\)", out):
            if b == "true":
                sol[int(tag)] |= 1 << int(c0)
        assert all(s.bit_count() >= W[v] for v, s in sol.items())
        assert all(
            not (sol[v] & sol[u])
            for l, v in enumerate(ix)
            for u in ix[:l]
            if (1 << u) & G[v]
        )
    delctx(ctx)
    return sol
