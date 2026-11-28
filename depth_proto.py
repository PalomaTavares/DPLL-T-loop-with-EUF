from bench import make_mixed_instance, cvc5_sat
from combination_solvers import solve
from polite_combination import vsets
from purification import Purification


if __name__ == "__main__":
    print(f"{'k':>2}{'n':>3}{'fd':>3}{'ld':>3} |{'Vg':>4}{'Vr':>4} | {'gen':>6}{'res':>6} | cvc5  ok")
    grid = [(k, n, fd, ld)
            for k in (1, 2)
            for n in (0, 1, 2)
            for fd in (1, 2, 3)
            for ld in (1, 2, 3)]
    for k, n, fd, ld in grid:
        for unsat in (True, False):
            inst = make_mixed_instance(k, n, fd, ld, unsat)
            lits, vs = inst["literals"], inst["var_sorts"]
            purified = Purification().purify(lits, vs)
            Vg, Vr = vsets(purified)
            r = {m: solve(lits, vs, m)["result"] for m in ("general", "restricted")}
            oracle = "SAT" if cvc5_sat(inst) else "UNSAT"
            expected = "UNSAT" if unsat else "SAT"
            ok = r["general"] == r["restricted"] == oracle == expected
            print(f"{k:>2}{n:>3}{fd:>3}{ld:>3} |{len(Vg):>4}{len(Vr):>4} | {r['general']:>6}{r['restricted']:>6} | {oracle:>5} {'ok' if ok else 'MISMATCH'}")