from smtsolver.combination import euf_solver, adt_solver
from benchmarks.families import make_instance

def delta(eq=(), diseq=()):
    return {"equalities": list(eq), "disequalities": list(diseq)}

def test_unsat_n1_x_equals_w():
    inst = make_instance(1, unsat=True, k_shared=1)
    d = delta(eq=[("x", "w")])
    assert euf_solver(inst["phi1"], d) is False

def test_unsat_n1_x_differs_w():
    inst = make_instance(1, unsat=True, k_shared=1)
    d = delta(diseq=[("x", "w")])
    assert euf_solver(inst["phi1"], d) is True
    assert adt_solver(inst["phi2"], d) is False

def test_adt_accepts_x_equals_w():
    inst = make_instance(1, unsat=True, k_shared=1)
    d = delta(eq=[("x", "w")])
    assert adt_solver(inst["phi2"], d) is True

def test_sat_family_has_a_working_arrangement():
    inst = make_instance(1, unsat=False, k_shared=1)
    d = delta(diseq=[("x", "z")])
    assert euf_solver(inst["phi1"], d) is True