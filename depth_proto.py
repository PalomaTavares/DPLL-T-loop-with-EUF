import time
from bench import v, cons, f, NIL, to_smt2, cvc5_sat
from combination_solvers import solve
from polite_combination import vsets
from purification import Purification

def fpow(t, d):
    for _ in range(d):
        t = f(t)
    return t

def mixed_instance(k, n, fdepth, ldepth, unsat=True):
    """Mixed terms. fdepth: nesting of f inside each cons head. ldepth: number of cons cells (mixed heads) per list."""
    vs, lits = {}, []
    for g in range(1, k + 1):
        xs = [f"x{g}_{i}" for i in range(1, ldepth + 1)]
        ws = [f"w{g}_{i}" for i in range(1, ldepth + 1)]
        for nm in xs + ws: vs[nm] = "elem"
        vs[f"m{g}"] = "list"
        for side in (xs, ws):
            t = NIL
            for nm in reversed(side):
                t = cons(fpow(v(nm), fdepth), t)
            lits.append((v(f"m{g}"), t, True))
        # EUF side: group 1 contradicts, other groups agree
        a, b = fpow(v(xs[0]), fdepth), fpow(v(ws[0]), fdepth)
        lits.append((a, b, (g != 1) or (not unsat)))
    for i in range(1, n + 1):
        vs[f"y{i}"] = "elem"; vs[f"a{i}"] = "list"
    for i in range(1, n + 1):
        nxt = v(f"a{i+1}") if i < n else NIL
        lits.append((v(f"a{i}"), cons(v(f"y{i}"), nxt), True))
    return lits, vs

def as_inst(lits, vs):
    p = Purification().purify(lits, vs)
    return p

if __name__ == "__main__":
    print(f"{'k':>2}{'n':>3}{'fd':>3}{'ld':>3} |{'Vg':>4}{'Vr':>4} | {'gen':>6}{'res':>6} | cvc5  ok")
    for k, n, fd, ld in [(1,2,1,1),(1,2,2,1),(1,2,4,1),(1,2,1,2),(1,2,1,3),(2,2,1,1),(2,2,1,2),(1,0,3,1)]:
        lits, vs = mixed_instance(k, n, fd, ld)
        p = as_inst(lits, vs); Vg, Vr = vsets(p)
        r = {m: solve(lits, vs, m)["result"] for m in ("general", "restricted")}
        inst = {"phi1": p["phi1"], "phi2": p["phi2"], "var_sorts": p["var_sorts"]}
        oracle = "SAT" if cvc5_sat(inst) else "UNSAT"
        print(f"{k:>2}{n:>3}{fd:>3}{ld:>3} |{len(Vg):>4}{len(Vr):>4} | {r['general']:>6}{r['restricted']:>6} | {oracle:>5} {'ok' if r['general']==r['restricted']==oracle else 'MISMATCH'}")