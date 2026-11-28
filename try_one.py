from bench import make_instance, cvc5_sat
from polite_combination import vsets
from combination_solvers import solve


inst = make_instance(1, unsat=True, k_shared=1)
Vg, Vr = vsets(inst)

print("V geral    :", sorted(Vg))
print("V restrito :", sorted(Vr))
print("cvc5       :", "sat" if cvc5_sat(inst) else "unsat")
print()
for mode in ("restricted", "general"):
    print(mode, solve(inst["literals"], inst["var_sorts"], mode))