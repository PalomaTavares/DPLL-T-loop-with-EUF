# Implemented by AI
import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cvc5
from smtsolver.terms import DatatypeTermBuilder
 
CONSTRUCTORS = {"cons", "nil"}
VARS = ["a", "b", "c", "d"]
 
 
def var(n):
    """Create a variable term named ``n``."""
    return (n, ())
NIL = ("nil", ())
def cons(h, t):
    """Create a ``cons(h, t)`` term."""
    return ("cons", (h, t))
def f(x):
    """Create an ``f(x)`` term."""
    return ("f", (x,))
 
 
# Custom solver ---------------------------
def mine_is_sat(eqs, diseqs):
    """Check a datatype formula directly using ``DatatypeTermBuilder``.

    Equalities and disequalities are supplied as pairs of tuple terms. The
    function resolves every term before merging so hash consing cannot hide
    distinct terms in the consistency check.
    """
    b = DatatypeTermBuilder(CONSTRUCTORS)
    # Create ALL terms before merging (avoid hash-consing masking results)
    for l, r in eqs + diseqs:
        b.resolve(l); b.resolve(r)
    for l, r in eqs:
        b.union(b.resolve(l).id, b.resolve(r).id)
    ok, _reason = b.check()
    if not ok:
        return False
    return bool(b.check_disequalities(diseqs))
 
 
# CVC5 -------------------------------------------------------
def to_smt(t):
    """Serialize a tuple term as SMT-LIB syntax."""
    s, ch = t
    return s if not ch else f"({s} {' '.join(to_smt(c) for c in ch)})"
 
 
def collect(t, consts, funcs):
    """Collect constants and function symbols needed to declare a datatype formula."""
    s, ch = t
    if s in CONSTRUCTORS:
        pass
    elif not ch:
        consts.add(s)
    else:
        funcs.add((s, len(ch)))
    for c in ch:
        collect(c, consts, funcs)
 
 
def to_smt2(eqs, diseqs):
    """Encode equalities and disequalities as a complete SMT-LIB2 formula."""
    consts, funcs = set(), set()
    for l, r in eqs + diseqs:
        collect(l, consts, funcs); collect(r, consts, funcs)
    out = ["(set-logic QF_UFDT)",
           "(declare-datatypes ((L 0)) (((nil) (cons (hd L) (tl L)))))"]
    out += [f"(declare-fun {c} () L)" for c in sorted(consts)]
    out += [f"(declare-fun {s} ({' '.join(['L'] * n)}) L)" for s, n in sorted(funcs)]
    out += [f"(assert (= {to_smt(l)} {to_smt(r)}))" for l, r in eqs]
    out += [f"(assert (not (= {to_smt(l)} {to_smt(r)})))" for l, r in diseqs]
    out.append("(check-sat)")
    return "\n".join(out)
 
 
def cvc5_is_sat(smt2):
    """Invoke cvc5 on an SMT-LIB2 string and return whether it is SAT."""
    slv = cvc5.Solver()
    p = cvc5.InputParser(slv)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt2, "gen")
    sm = p.getSymbolManager()
    res = None
    while True:
        cmd = p.nextCommand()
        if cmd.isNull():
            break
        o = cmd.invoke(slv, sm)
        if o:
            res = o.strip()
    if res not in ("sat", "unsat"):
        raise RuntimeError(f"cvc5 returned {res!r}")
    return res == "sat"
 
# Generation -------------------------------------------------
def rand_term(rng, depth):
    """Generate a random variable, ``nil``, ``cons``, or ``f`` term."""
    if depth == 0 or rng.random() < 0.3:
        return NIL if rng.random() < 0.2 else var(rng.choice(VARS))
    if rng.random() < 0.7:
        return cons(rand_term(rng, depth - 1), rand_term(rng, depth - 1))
    return f(rand_term(rng, depth - 1))
 
 
def rand_formula(rng):
    """Generate random equalities and optional disequalities for validation."""
    eqs = [(rand_term(rng, 2), rand_term(rng, 2)) for _ in range(rng.randint(1, 4))]
    diseqs = [(rand_term(rng, 2), rand_term(rng, 2)) for _ in range(rng.randint(0, 2))]
    return eqs, diseqs
 
 
HAND = {
    "clash_direto":      ([(cons(var("a"), var("b")), NIL)], []),
    "ciclo":             ([(var("x"), cons(var("a"), var("x")))], []),
    "ciclo_dois":        ([(var("x"), cons(var("a"), var("y"))),
                           (var("y"), cons(var("b"), var("x")))], []),
    "clash_via_inj":     ([(cons(var("a"), NIL), cons(var("b"), cons(var("c"), var("d"))))], []),
    "mesmo_construtor":  ([(cons(var("a"), var("b")), cons(var("c"), var("d")))], []),
    "inj_vs_diseq":      ([(cons(var("a"), var("b")), cons(var("c"), var("d")))],
                          [(var("a"), var("c"))]),
    "f_nao_injetiva":    ([(f(var("a")), f(var("b")))], [(var("a"), var("b"))]),
    "congruencia":       ([(var("a"), var("b"))], [(f(var("a")), f(var("b")))]),
    "f_nao_construtor":  ([(var("x"), f(var("x")))], []),
}
 
 
def main():
    """Compare hand-written and random datatype formulas with cvc5."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
 
    bad = 0
    print("== hand-written cases ==")
    for name, (eqs, diseqs) in HAND.items():
        m, c = mine_is_sat(eqs, diseqs), cvc5_is_sat(to_smt2(eqs, diseqs))
        print(f"[{'OK' if m == c else 'MISMATCH'}] {name:18s} mine={'sat' if m else 'unsat':5s} cvc5={'sat' if c else 'unsat'}")
        bad += m != c
 
    print(f"== {args.n} random formulas (seed={args.seed}) ==")
    rng = random.Random(args.seed)
    counts = {"sat": 0, "unsat": 0}
    for i in range(args.n):
        eqs, diseqs = rand_formula(rng)
        smt2 = to_smt2(eqs, diseqs)
        c = cvc5_is_sat(smt2)
        try:
            m = mine_is_sat(eqs, diseqs)
        except Exception as e:           # A crash is also a bug
            print(f"[CRASH] #{i}: {type(e).__name__}: {e}\n{smt2}\n"); bad += 1; continue
        counts["sat" if c else "unsat"] += 1
        if m != c:
            bad += 1
            print(f"[MISMATCH] #{i}: mine={'sat' if m else 'unsat'} cvc5={'sat' if c else 'unsat'}\n{smt2}\n")
            if bad >= 5:
                print("too many disagreements; stopping."); break
    print(f"cvc5 reported sat={counts['sat']} unsat={counts['unsat']} (both must be > 0)")
    print("RESULT:", "everything agrees" if bad == 0 else f"{bad} problem(s)")
    raise SystemExit(1 if bad else 0)
 
 
if __name__ == "__main__":
    main()
