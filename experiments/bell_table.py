import argparse
import csv
import time

from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from benchmarks.bell import bell
from smtsolver.combination import solve
from smtsolver.polite import vsets
from smtsolver.purification import Purification


def run(inst, mode):
    """Solve one instance in one mode and return counters, result, and runtime."""
    stats = {"arrangements_tested": 0, "euf_calls": 0, "adt_calls": 0}
    t0 = time.perf_counter()
    out = solve(inst["literals"], inst["var_sorts"], mode, stats=stats)
    return {**stats, "result": out["result"]}, time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ks", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--ns", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--sat", action="store_true", help="also run SAT variants")
    ap.add_argument("--out", default="data/bell_table.csv")
    a = ap.parse_args()

    rows = []
    hdr = (f"{'k':>2}{'n':>3}{'verdict':>8} | {'|Vg|':>4}{'Bell':>8}{'tested':>8}{'euf':>8}{'adt':>8}{'time':>9}"
           f" | {'|Vr|':>4}{'Bell':>6}{'tested':>8}{'euf':>6}{'adt':>6}{'time':>9} | agree")
    print(hdr)
    for unsat in ([True, False] if a.sat else [True]):
        for k in a.ks:
            for n in a.ns:
                inst = make_instance(n, unsat=unsat, k_shared=k)
                Vg, Vr = vsets(Purification().purify(inst["literals"], inst["var_sorts"]))
                g, tg = run(inst, "general")
                r, tr = run(inst, "restricted")
                oracle = "SAT" if cvc5_sat(inst) else "UNSAT"
                agree = g["result"] == r["result"] == oracle
                row = dict(k=k, n=n, verdict=oracle,
                           Vg=len(Vg), bell_Vg=bell(len(Vg)), gen_tested=g["arrangements_tested"],
                           gen_euf=g["euf_calls"], gen_adt=g["adt_calls"], gen_s=round(tg, 4),
                           Vr=len(Vr), bell_Vr=bell(len(Vr)), res_tested=r["arrangements_tested"],
                           res_euf=r["euf_calls"], res_adt=r["adt_calls"], res_s=round(tr, 4),
                           agree=agree)
                rows.append(row)
                print(f"{k:>2}{n:>3}{oracle:>8} | {len(Vg):>4}{row['bell_Vg']:>8}{row['gen_tested']:>8}"
                      f"{row['gen_euf']:>8}{row['gen_adt']:>8}{tg:>9.3f}"
                      f" | {len(Vr):>4}{row['bell_Vr']:>6}{row['res_tested']:>8}{row['res_euf']:>6}"
                      f"{row['res_adt']:>6}{tr:>9.3f} | {'ok' if agree else 'MISMATCH'}", flush=True)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", a.out)


if __name__ == "__main__":
    main()