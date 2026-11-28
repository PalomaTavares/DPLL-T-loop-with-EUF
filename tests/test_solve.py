import copy
import pytest
from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from smtsolver.combination import run_instance, solve

GRID = [(k, n) for k in (1, 2) for n in (0, 1, 2, 3)]


def v(name):
    return (name, ())


def f(x):
    return ("f", (x,))


def cons(h, t):
    return ("cons", (h, t))


NIL = ("nil", ())


# 1. On the benchmark family purify is the identity, so solve must behave exactly like run_instance.
@pytest.mark.parametrize("mode", ["restricted", "general"])
@pytest.mark.parametrize("unsat", [True, False])
@pytest.mark.parametrize("k,n", GRID)
def test_solve_equals_run_instance_on_benchmark(k, n, unsat, mode):
    inst = make_instance(n, unsat=unsat, k_shared=k)
    got = solve(inst["phi1"] + inst["phi2"], inst["var_sorts"], mode)
    assert got == run_instance(inst, mode)


# 2. Genuinely mixed input (compound term inside cons): answer must match cvc5 in both modes.
def mixed(unsat):
    sorts = {"a": "elem", "b": "elem", "m": "list"}
    lits = [(v("m"), cons(f(v("a")), NIL), True),
            (v("m"), cons(f(v("b")), NIL), True)]
    if unsat:
        lits.append((f(f(v("a"))), f(f(v("b"))), False))     # forced equal by injectivity + congruence
    else:
        sorts["c"] = "elem"
        lits.append((f(f(v("a"))), f(v("c")), False))
    return lits, sorts


def cvc5_on(lits, sorts):
    return cvc5_sat({"phi1": lits, "phi2": [], "var_sorts": sorts})


@pytest.mark.parametrize("mode", ["restricted", "general"])
@pytest.mark.parametrize("unsat", [True, False])
def test_mixed_input_matches_cvc5(unsat, mode):
    lits, sorts = mixed(unsat)
    expected = "SAT" if cvc5_on(lits, sorts) else "UNSAT"
    assert solve(lits, sorts, mode)["result"] == expected


# 3. solve must not modify what the caller passed in.
def test_solve_does_not_mutate_inputs():
    lits, sorts = mixed(True)
    lits0, sorts0 = copy.deepcopy(lits), copy.deepcopy(sorts)
    solve(lits, sorts, "general")
    assert lits == lits0 and sorts == sorts0


# 4. Two calls in a row give the same answer (no counter/state leaking between calls).
@pytest.mark.parametrize("mode", ["restricted", "general"])
def test_solve_is_repeatable(mode):
    lits, sorts = mixed(True)
    assert solve(lits, sorts, mode) == solve(lits, sorts, mode)