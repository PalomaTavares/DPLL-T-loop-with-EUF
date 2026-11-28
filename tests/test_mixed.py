import pytest

from benchmarks.families import make_mixed_instance
from benchmarks.oracle import cvc5_sat
from smtsolver.combination import solve
from smtsolver.polite import vsets
from smtsolver.purification import Purification

MAX_VG = 9     # Bell(9) = 21147 arrangements in the worst (UNSAT) case

GRID = [(k, n, fd, ld)
        for k in (1, 2)
        for n in (0, 1, 2)
        for fd in (1, 2, 3)
        for ld in (1, 2, 3)
        if 2 * k * ld + n <= MAX_VG]


@pytest.mark.parametrize("unsat", [True, False])
@pytest.mark.parametrize("k,n,fd,ld", GRID)
def test_mixed_matches_cvc5(k, n, fd, ld, unsat):
    inst = make_mixed_instance(k, n, fd, ld, unsat)
    lits, vs = inst["literals"], inst["var_sorts"]
    expected = "UNSAT" if unsat else "SAT"

    assert ("SAT" if cvc5_sat(inst) else "UNSAT") == expected      # the family does what it says
    for mode in ("general", "restricted"):
        assert solve(lits, vs, mode)["result"] == expected


@pytest.mark.parametrize("k,n,ld", [(1, 2, 1), (1, 2, 3), (2, 1, 2)])
def test_interface_variables_grow_with_cons_depth_not_f_depth(k, n, ld):
    """|Vr| = 2*k*ld whatever the nesting of f; |Vg| = |Vr| + n."""
    sizes = set()
    for fd in (1, 2, 4):
        inst = make_mixed_instance(k, n, fd, ld, True)
        Vg, Vr = vsets(Purification().purify(inst["literals"], inst["var_sorts"]))
        sizes.add((len(Vg), len(Vr)))
    assert sizes == {(2 * k * ld + n, 2 * k * ld)}