import pytest
from benchmarks.families import make_instance
from benchmarks.oracle import cvc5_sat
from benchmarks.bell import bell
from smtsolver.polite import vsets
from smtsolver.combination import run_instance

GRID = [(k, n) for k in (1, 2) for n in (0, 1, 2, 3)]


@pytest.mark.parametrize("mode", ["restricted", "general"])
@pytest.mark.parametrize("unsat", [True, False])
@pytest.mark.parametrize("k,n", GRID)
def test_result_matches_cvc5(k, n, unsat, mode):
    inst = make_instance(n, unsat=unsat, k_shared=k)
    expected = "SAT" if cvc5_sat(inst) else "UNSAT"
    assert run_instance(inst, mode)["result"] == expected


@pytest.mark.parametrize("mode", ["restricted", "general"])
@pytest.mark.parametrize("k,n", GRID)
def test_unsat_visits_every_arrangement(k, n, mode):
    inst = make_instance(n, unsat=True, k_shared=k)
    Vg, Vr = vsets(inst)
    V = Vg if mode == "general" else Vr
    out = run_instance(inst, mode)
    assert out["result"] == "UNSAT"
    assert out["arrangements_tested"] == bell(len(V))
    assert out["euf_calls"] == out["arrangements_tested"]
    assert out["adt_calls"] <= out["euf_calls"]


def test_restricted_never_more_than_general():
    for k, n in GRID:
        inst = make_instance(n, unsat=True, k_shared=k)
        r = run_instance(inst, "restricted")["arrangements_tested"]
        g = run_instance(inst, "general")["arrangements_tested"]
        assert r <= g


def test_reference_numbers_k1_n1():
    inst = make_instance(1, unsat=True, k_shared=1)
    assert run_instance(inst, "restricted") == {"result": "UNSAT", "arrangements_tested": 2, "euf_calls": 2, "adt_calls": 1}
    assert run_instance(inst, "general") == {"result": "UNSAT", "arrangements_tested": 5, "euf_calls": 5, "adt_calls": 3}