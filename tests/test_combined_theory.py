import random
import pytest
import cvc5

from smtsolver.abstraction import AtomMap
from smtsolver.dpllt import DPLLT, make_combined
from smtsolver.combination import solve
from benchmarks.oracle import lit

MODES = ["restricted", "general"]


# ---------------------------------------------------------------- term helpers
def v(n):
    return (n, ())


def f(x):
    return ("f", (x,))


def cons(h, t):
    return ("cons", (h, t))


NIL = ("nil", ())
SORTS = {"a": "elem", "b": "elem", "c": "elem", "d": "elem", "m": "list", "n": "list"}


def fresh_stats():
    return {"arrangements_tested": 0, "euf_calls": 0, "adt_calls": 0}


# ---------------------------------------------------------------- cvc5 oracle for CNF
def cvc5_cnf_sat(clauses):
    """clauses: list of lists of (t1, t2, positive)."""
    sort = {"elem": "E", "list": "L"}
    out = ["(set-logic ALL)", "(declare-sort E 0)",
           "(declare-datatypes ((L 0)) (((nil) (cons (hd E) (tl L)))))",
           "(declare-fun f (E) E)"]
    out += [f"(declare-fun {n} () {sort[s]})" for n, s in sorted(SORTS.items())]
    for cl in clauses:
        parts = [lit(l) for l in cl]
        out.append("(assert " + (parts[0] if len(parts) == 1 else "(or " + " ".join(parts) + ")") + ")")
    out.append("(check-sat)")
    slv = cvc5.Solver()
    p = cvc5.InputParser(slv)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, "\n".join(out), "cnf")
    sm = p.getSymbolManager()
    res = None
    while True:
        cmd = p.nextCommand()
        if cmd.isNull():
            break
        o = cmd.invoke(slv, sm)
        if o:
            res = o.strip()
    assert res in ("sat", "unsat"), res
    return res == "sat"


def run_loop(clauses, mode, stats):
    """Encode triples as atom ids and run the DPLL(T) loop with the combined theory."""
    amap = AtomMap()
    int_clauses = []
    for cl in clauses:
        ic = []
        for t1, t2, pos in cl:
            vid = amap.atom_of(t1, t2)
            ic.append(vid if pos else -vid)
        int_clauses.append(ic)
    loop = DPLLT(amap, theory_class=make_combined(SORTS, mode, stats))
    sat, _ = loop.solve(int_clauses)
    return sat


# ---------------------------------------------------------------- hand-made cases
def disj_case(branch_unsat):
    """m = cons(a,nil) and m = cons(b,nil) force a = b. The clause (f(a)!=f(b) or c=d)
    is only satisfiable through c = d, and this is discovered only by the combination."""
    last = [(c_, d_, False)] if branch_unsat else []
    return [[(v("m"), cons(v("a"), NIL), True)],
            [(v("m"), cons(v("b"), NIL), True)],
            [(f(v("a")), f(v("b")), False), (v("c"), v("d"), True)]] + ([last] if last else [])


c_, d_ = v("c"), v("d")


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("branch_unsat", [True, False])
def test_disjunction_needs_the_combination(branch_unsat, mode):
    clauses = disj_case(branch_unsat)
    assert run_loop(clauses, mode, fresh_stats()) == cvc5_cnf_sat(clauses)
    assert cvc5_cnf_sat(clauses) == (not branch_unsat)     # sanity: the case does what it says


# ---------------------------------------------------------------- witness case (no elem var in phi2)
@pytest.mark.parametrize("mode", MODES)
def test_model_without_elem_variable_in_phi2(mode):
    clauses = [[(v("m"), NIL, True)]]
    stats = fresh_stats()
    assert run_loop(clauses, mode, stats) is True
    # one arrangement: general -> {w}; restricted -> empty set (w is not in phi1)
    assert stats["arrangements_tested"] == 1


@pytest.mark.parametrize("mode", MODES)
def test_solve_with_no_elem_variable_does_not_raise(mode):
    out = solve([(v("m"), NIL, True)], SORTS, mode)
    assert out["result"] == "SAT"
    assert out["arrangements_tested"] == 1


@pytest.mark.parametrize("mode", MODES)
def test_clash_without_elem_variable_is_still_unsat(mode):
    clauses = [[(v("m"), NIL, True)], [(v("m"), cons(v("a"), NIL), True)]]
    assert run_loop(clauses, mode, fresh_stats()) is False


# ---------------------------------------------------------------- counters
@pytest.mark.parametrize("mode", MODES)
def test_counters_accumulate_and_are_consistent(mode):
    clauses = disj_case(True)
    s1 = fresh_stats()
    run_loop(clauses, mode, s1)
    assert s1["arrangements_tested"] >= 1
    assert s1["euf_calls"] == s1["arrangements_tested"]
    assert 0 <= s1["adt_calls"] <= s1["euf_calls"]
    s2 = fresh_stats()
    run_loop(clauses, mode, s2)
    run_loop(clauses, mode, s2)                 # same stats object, two runs -> exactly double
    assert s2 == {k: 2 * x for k, x in s1.items()}


def test_restricted_never_enumerates_more_than_general():
    clauses = disj_case(True)
    sg, sr = fresh_stats(), fresh_stats()
    run_loop(clauses, "general", sg)
    run_loop(clauses, "restricted", sr)
    assert sr["arrangements_tested"] <= sg["arrangements_tested"]


# ---------------------------------------------------------------- random cross-validation
ELEM = [v("a"), v("b"), v("c"), v("d"), f(v("a")), f(v("b")), f(f(v("a"))), f(v("c"))]
LIST = [v("m"), v("n"), NIL, cons(v("a"), NIL), cons(v("b"), v("m")), cons(f(v("a")), NIL),
        cons(v("a"), v("n")), cons(v("c"), cons(v("a"), NIL)), cons(f(v("b")), v("n"))]


def random_cnf(rng):
    def lit():
        pool = ELEM if rng.random() < 0.5 else LIST
        t1, t2 = rng.sample(pool, 2)
        return (t1, t2, rng.random() < 0.6)
    return [[lit() for _ in range(rng.randint(1, 3))] for _ in range(rng.randint(2, 5))]


@pytest.mark.parametrize("mode", MODES)
def test_random_mixed_cnfs_agree_with_cvc5(mode):
    rng = random.Random(0)
    seen = {True: 0, False: 0}
    for _ in range(300):
        cnf = random_cnf(rng)
        expected = cvc5_cnf_sat(cnf)
        seen[expected] += 1
        assert run_loop(cnf, mode, fresh_stats()) == expected, cnf
    assert seen[True] > 20 and seen[False] > 20, seen      # the sample must exercise both answers