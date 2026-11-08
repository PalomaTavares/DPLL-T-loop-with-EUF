from bench import make_instance, cvc5_sat, vsets
from combination_solvers import run_instance

inst = make_instance(1, unsat=True, k_shared=1)
Vg, Vr = vsets(inst)

print("V geral    :", sorted(Vg))
print("V restrito :", sorted(Vr))
print("cvc5       :", "sat" if cvc5_sat(inst) else "unsat")
print()
for mode in ("restricted", "general"):
    print(mode, run_instance(inst, mode))