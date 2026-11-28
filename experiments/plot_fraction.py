import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = sys.argv[1] if len(sys.argv) > 1 else "data/bell_table.csv"
out = sys.argv[2] if len(sys.argv) > 2 else "data/fraction.png"
rows = [r for r in csv.DictReader(open(src)) if r["verdict"] == "UNSAT"]   # full enumeration only

pts = []
for r in rows:
    vg, vr = int(r["Vg"]), int(r["Vr"])
    pts.append(dict(k=int(r["k"]), n=int(r["n"]), frac=vr / vg,
                    arr=int(r["gen_tested"]) / int(r["res_tested"]),
                    time=float(r["gen_s"]) / max(float(r["res_s"]), 1e-4)))

print(f"{'k':>2}{'n':>3}{'|Vr|/|Vg|':>11}{'arr gen/res':>13}{'time gen/res':>14}")
for p in sorted(pts, key=lambda p: -p["frac"]):
    print(f"{p['k']:>2}{p['n']:>3}{p['frac']:>11.2f}{p['arr']:>13.1f}{p['time']:>14.1f}")

fig, ax = plt.subplots(figsize=(5.6, 4.2))
for k in sorted({p["k"] for p in pts}):
    s = sorted((p for p in pts if p["k"] == k), key=lambda p: p["frac"])
    ax.plot([p["frac"] for p in s], [p["arr"] for p in s], "o-", label=f"k={k}")
ax.set_yscale("log")
ax.set_xlabel("fraction of shared variables  |Vr| / |Vg|")
ax.set_ylabel("arrangements: general / restricted")
ax.axhline(1, color="k", lw=0.6, ls="--")
ax.legend()
fig.tight_layout()
fig.savefig(out, dpi=160)
print("wrote", out)