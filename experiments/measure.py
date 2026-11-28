"""Measure solver runtime and theory-call statistics across benchmark configurations."""

import argparse, csv, platform, sys, time
from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from benchmarks.bell import bell
from smtsolver.combination import solve
from smtsolver.polite import vsets
from smtsolver.purification import Purification


def timed(inst, mode, reps):
    """Run an instance repeatedly and return counters plus minimum runtime."""
    best = None
    stats = None
    for _ in range(reps):
        stats = {"arrangements_tested": 0, "euf_calls": 0, "adt_calls": 0}
        t0 = time.perf_counter()
        solve(inst["literals"], inst["var_sorts"], mode, stats=stats)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return stats, best


def cvc5_seconds(inst, reps=3):
    """Run cvc5 repeatedly and return the minimum wall-clock runtime."""
    best = None
    for _ in range(reps):
        t0 = time.perf_counter()
        cvc5_sat(inst)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=120.0, help="maximum estimated seconds per configuration")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", default="data/measurements.csv")
    a = ap.parse_args()
 
    # Calibration: average cost per arrangement for a representative instance
    cal = make_instance(3, unsat=True, k_shared=1)
    out, dt = timed(cal, "general", 1)
    per_arr = dt / out["arrangements_tested"]
    print(f"calibration: {per_arr*1e3:.3f} ms per arrangement ({out['arrangements_tested']} arrangements in {dt:.2f}s)")
 
    rows = []
    for k in (1, 2, 3):
        for n in (0, 2, 4, 6):
            inst = make_instance(n, unsat=True, k_shared=k)
            purified = Purification().purify(inst["literals"], inst["var_sorts"])
            Vg, Vr = vsets(purified)
            t_cvc5 = cvc5_seconds(inst)
            for mode, V in (("restricted", Vr), ("general", Vg)):
                est = bell(len(V)) * per_arr
                if est > a.budget:
                    print(f"k={k} n={n} {mode:10s} |V|={len(V):2d}  PULADO (estimado {est:.0f}s > {a.budget:.0f}s)")
                    rows.append(dict(k=k, n=n, mode=mode, V=len(V), bell=bell(len(V)), arrangements="",
                                     euf_calls="", adt_calls="", seconds="", cvc5_seconds=round(t_cvc5, 5),
                                     reps=0, skipped=1))
                    continue
                reps = a.reps if est < 5 else 1
                out, best = timed(inst, mode, reps)
                rows.append(dict(k=k, n=n, mode=mode, V=len(V), bell=bell(len(V)), arrangements=out["arrangements_tested"],
                                 euf_calls=out["euf_calls"], adt_calls=out["adt_calls"],
                                 seconds=round(best, 4), cvc5_seconds=round(t_cvc5, 5), reps=reps, skipped=0))
                print(f"k={k} n={n} {mode:10s} |V|={len(V):2d}  arr={out['arrangements_tested']:7d}  "
                      f"euf={out['euf_calls']:7d} adt={out['adt_calls']:7d}  {best:8.3f}s")
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nescrito {a.out} | python {sys.version.split()[0]} | {platform.platform()} | {platform.processor() or 'cpu n/d'}")
 
 
if __name__ == "__main__":
    main()

