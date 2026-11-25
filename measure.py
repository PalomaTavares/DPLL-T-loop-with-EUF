import argparse, csv, platform, sys, time
from bench import make_instance, bell
from combination_solvers import run_instance
from polite_combination import vsets

def timed(inst, mode, reps):
    best = None
    for _ in range(reps):
        t0 = time.perf_counter()
        out = run_instance(inst, mode)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)      # menor tempo = menos ruido
    return out, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=120.0, help="segundos maximos estimados por configuracao")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", default="measurements.csv")
    a = ap.parse_args()
 
    # calibracao: custo medio por arranjo numa instancia media
    cal = make_instance(3, unsat=True, k_shared=1)
    out, dt = timed(cal, "general", 1)
    per_arr = dt / out["arrangements_tested"]
    print(f"calibracao: {per_arr*1e3:.3f} ms por arranjo ({out['arrangements_tested']} arranjos em {dt:.2f}s)")
 
    rows = []
    for k in (1, 2, 3):
        for n in (0, 2, 4, 6):
            inst = make_instance(n, unsat=True, k_shared=k)
            Vg, Vr = vsets(inst)
            for mode, V in (("restricted", Vr), ("general", Vg)):
                est = bell(len(V)) * per_arr
                if est > a.budget:
                    print(f"k={k} n={n} {mode:10s} |V|={len(V):2d}  PULADO (estimado {est:.0f}s > {a.budget:.0f}s)")
                    rows.append(dict(k=k, n=n, mode=mode, V=len(V), bell=bell(len(V)), arrangements="",
                                     euf_calls="", adt_calls="", seconds="", reps="", skipped=1))
                    continue
                reps = a.reps if est < 5 else 1
                out, best = timed(inst, mode, reps)
                rows.append(dict(k=k, n=n, mode=mode, V=len(V), bell=bell(len(V)), arrangements=out["arrangements_tested"],
                                 euf_calls=out["euf_calls"], adt_calls=out["adt_calls"],
                                 seconds=round(best, 4), reps=reps, skipped=0))
                print(f"k={k} n={n} {mode:10s} |V|={len(V):2d}  arr={out['arrangements_tested']:7d}  "
                      f"euf={out['euf_calls']:7d} adt={out['adt_calls']:7d}  {best:8.3f}s")
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nescrito {a.out} | python {sys.version.split()[0]} | {platform.platform()} | {platform.processor() or 'cpu n/d'}")
 
 
if __name__ == "__main__":
    main()

