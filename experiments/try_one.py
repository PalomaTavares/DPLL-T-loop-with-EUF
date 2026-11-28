from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from smtsolver.polite import vsets
from smtsolver.combination import solve


inst = make_instance(1, unsat=True, k_shared=1)
Vg, Vr = vsets(inst)

print("V geral    :", sorted(Vg))
print("V restrito :", sorted(Vr))
print("cvc5       :", "sat" if cvc5_sat(inst) else "unsat")
print()
for mode in ("restricted", "general"):
    print(mode, solve(inst["literals"], inst["var_sorts"], mode))