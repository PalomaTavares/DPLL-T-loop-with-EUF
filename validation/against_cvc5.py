"""
i used ai to generate this file, but tested it myself.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cvc5
from smtsolver.dpllt import DPLLT
from smtsolver.abstraction import AtomMap


def _term_to_smt2(term):
    """Serialize a tuple term as an SMT-LIB2 S-expression."""
    symbol, children = term
    if not children:
        return symbol
    return f"({symbol} {' '.join(_term_to_smt2(c) for c in children)})"


def _collect_symbols(term, consts, funcs):
    """Collect declared constants and function symbols in a tuple term."""
    symbol, children = term
    arity = len(children)
    if arity == 0:
        consts.add(symbol)
    else:
        funcs.add((symbol, arity))
    for c in children:
        _collect_symbols(c, consts, funcs)


def clauses_to_smt2(clauses, AtomMap):
    """Builds an SMT-LIB2 (QF_UF) string equivalent to the given CNF clauses
    over equality atoms registered in AtomMap. Every variable id that
    appears in `clauses` must be a registered EUF atom (no free-standing
    Boolean variables) -- fine for pure-EUF test formulas."""
    consts, funcs = set(), set()
    atom_text = {}
    for vid in range(1, len(AtomMap) + 1):
        t1, t2 = AtomMap.atoms(vid)
        _collect_symbols(t1, consts, funcs)
        _collect_symbols(t2, consts, funcs)
        atom_text[vid] = f"(= {_term_to_smt2(t1)} {_term_to_smt2(t2)})"

    lines = ["(set-logic QF_UF)", "(declare-sort U 0)"]
    for c in sorted(consts):
        lines.append(f"(declare-fun {c} () U)")
    for f, arity in sorted(funcs):
        args = " ".join(["U"] * arity)
        lines.append(f"(declare-fun {f} ({args}) U)")

    for clause in clauses:
        lits = []
        for lit in clause:
            vid = abs(lit)
            text = atom_text[vid]
            lits.append(text if lit > 0 else f"(not {text})")
        if len(lits) == 1:
            lines.append(f"(assert {lits[0]})")
        else:
            lines.append(f"(assert (or {' '.join(lits)}))")

    lines.append("(check-sat)")
    return "\n".join(lines)


def run_cvc5(clauses, AtomMap, keep_smt2_as=None):
    """Runs the formula through real cvc5. Returns True (sat), False (unsat).
    If keep_smt2_as is given, also writes the generated .smt2 to that path
    (handy for inspecting what was actually sent to cvc5, or for re-running
    it later with a standalone cvc5 binary)."""
    smt2_text = clauses_to_smt2(clauses, AtomMap)
    if keep_smt2_as:
        directory = os.path.dirname(keep_smt2_as)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(keep_smt2_as, "w") as fh:
            fh.write(smt2_text + "\n")

    solver = cvc5.Solver()
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt2_text, "generated")
    sm = parser.getSymbolManager()
    result = None
    while True:
        cmd = parser.nextCommand()
        if cmd.isNull():
            break
        out = cmd.invoke(solver, sm)
        if out:
            result = out.strip()
    if result not in ("sat", "unsat"):
        raise RuntimeError(f"unexpected cvc5 result: {result!r}")
    return result == "sat"


def cross_validate(name, clauses, AtomMap, num_vars, keep_smt2_as=None):
    """Runs both solvers, prints a one-line verdict, and raises if they
    disagree (that disagreement is exactly the kind of bug you want to
    catch immediately, not three weeks later)."""
    sat_mine, model = DPLLT(AtomMap).solve(clauses, num_vars)
    sat_cvc5 = run_cvc5(clauses, AtomMap, keep_smt2_as=keep_smt2_as)
    status = "OK" if sat_mine == sat_cvc5 else "MISMATCH"
    print(f"[{status}] {name}: mine={'sat' if sat_mine else 'unsat'}  "
          f"cvc5={'sat' if sat_cvc5 else 'unsat'}")
    if sat_mine != sat_cvc5:
        raise AssertionError(
            f"{name}: solvers disagree (mine={sat_mine}, cvc5={sat_cvc5})"
        )
    return sat_mine, model


if __name__ == "__main__":
    from smtsolver.abstraction import AtomMap

    A = ("a", [])
    B = ("b", [])
    C = ("c", [])
    FA = ("f", [A])
    FB = ("f", [B])

    # Example 2 from earlier: (a=b OR a=c) AND f(a)!=f(b)
    am1 = AtomMap()
    p1 = am1.atom_of_terms(A, B)
    p2 = am1.atom_of_terms(A, C)
    p3 = am1.atom_of_terms(FA, FB)
    cross_validate(
        "example2",
        [[p1, p2], [-p3]],
        am1, num_vars=3,
        keep_smt2_as="smt2/auto_example2.smt2",
    )

    # direct conflict: a=b AND f(a)!=f(b)
    am2 = AtomMap()
    p1 = am2.atom_of_terms(A, B)
    p3 = am2.atom_of_terms(FA, FB)
    cross_validate("direct_conflict", [[p1], [-p3]], am2, num_vars=2)

    # consistent: a=b AND f(a)=f(b)
    am3 = AtomMap()
    p1 = am3.atom_of_terms(A, B)
    p3 = am3.atom_of_terms(FA, FB)
    cross_validate("consistent", [[p1], [p3]], am3, num_vars=2)

    print()
    print("all tested formulas agree with cvc5")