from smtsolver.abstraction import AtomMap, atomMap
from smtsolver.dpllt import DPLLT

A = ("a", [])
B = ("b", [])
C = ("c", [])
FA = ("f", [A])
FB = ("f", [B])


def test_example2_sat():
    # (a = b OR a = c) AND f(a) != f(b)
    # Hand-traced earlier: expected SAT, with a=c, a!=b, f(a)!=f(b).
    am = atomMap()
    p1 = am.atom_of_terms(A, B)   # a = b
    p2 = am.atom_of_terms(A, C)   # a = c
    p3 = am.atom_of_terms(FA, FB)  # f(a) = f(b)

    clauses = [
        [p1, p2],   # a=b OR a=c
        [-p3],      # f(a) != f(b)
    ]
    solver = DPLLT(am)
    sat, model = solver.solve(clauses, num_vars=3)
    print("Example 2 (expected SAT):", "SAT" if sat else "UNSAT", model)
    assert sat, "esperava SAT"
    model_set = set(model)
    assert p2 in model_set, "esperava a=c no modelo"
    assert -p1 in model_set, "esperava a!=b no modelo"
    assert -p3 in model_set, "esperava f(a)!=f(b) no modelo"


def test_direct_conflict_unsat():
    # a = b AND f(a) != f(b)  -> UNSAT (classic congruence conflict)
    am = atomMap()
    p1 = am.atom_of_terms(A, B)
    p3 = am.atom_of_terms(FA, FB)
    clauses = [
        [p1],
        [-p3],
    ]
    solver = DPLLT(am)
    sat, model = solver.solve(clauses, num_vars=2)
    print("a=b AND f(a)!=f(b) (expected UNSAT):", "SAT" if sat else "UNSAT")
    assert not sat, "esperava UNSAT"


def test_satisfiable_simple():
    # a = b AND f(a) = f(b)  -> SAT (consistent with congruence)
    am = atomMap()
    p1 = am.atom_of_terms(A, B)
    p3 = am.atom_of_terms(FA, FB)
    clauses = [
        [p1],
        [p3],
    ]
    solver = DPLLT(am)
    sat, model = solver.solve(clauses, num_vars=2)
    print("a=b AND f(a)=f(b) (expected SAT):", "SAT" if sat else "UNSAT")
    assert sat, "esperava SAT"


if __name__ == "__main__":
    test_example2_sat()
    test_direct_conflict_unsat()
    test_satisfiable_simple()
    print()
    print("todos os testes passaram")