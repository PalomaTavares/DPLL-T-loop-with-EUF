import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cvc5
from smtsolver.abstraction import AtomMap
from smtsolver.dpllt import DPLLT, EUFTheory, DataTypeTheory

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

def rand_term(rng, depth, dt):
    """Generate a random term for EUF or algebraic-datatype validation."""
    if depth == 0 or rng.random() < 0.3:
        return NIL if (dt and rng.random() < 0.2) else var(rng.choice(VARS))
    if dt and rng.random() < 0.6:
        return cons(rand_term(rng, depth-1, dt), rand_term(rng, depth-1, dt))
    return f(rand_term(rng, depth-1, dt))

def rand_cnf(rng, dt):
    """Create random equality atoms and a random CNF clause set."""
    am = AtomMap()
    atoms = []
    for _ in range(rng.randint(3, 7)):
        t1, t2 = rand_term(rng, 2, dt), rand_term(rng, 2, dt)
        atoms.append(am.atom_of_terms(t1, t2))
    atoms = sorted(set(atoms))
    clauses = []
    for _ in range(rng.randint(2, 6)):
        k = rng.randint(1, 3)
        vs = rng.sample(atoms, min(k, len(atoms)))
        clauses.append([v if rng.random() < 0.5 else -v for v in vs])
    return am, clauses

def tsmt(t):
    """Serialize a tuple term as SMT-LIB syntax."""
    s, ch = t
    return s if not ch else f"({s} {' '.join(tsmt(c) for c in ch)})"

def collect(t, consts, funcs, dt):
    """Collect declarations needed for an EUF or datatype term."""
    s, ch = t
    if dt and s in ("cons", "nil"): pass
    elif not ch: consts.add(s)
    else: funcs.add((s, len(ch)))
    for c in ch: collect(c, consts, funcs, dt)

def to_smt2(am, clauses, dt):
    """Encode random atom clauses as a complete SMT-LIB2 formula."""
    consts, funcs, text = set(), set(), {}
    used = {abs(l) for c in clauses for l in c}
    for vid in used:
        t1, t2 = am.atoms(vid)
        collect(t1, consts, funcs, dt); collect(t2, consts, funcs, dt)
        text[vid] = f"(= {tsmt(t1)} {tsmt(t2)})"
    sort = "L" if dt else "U"
    out = ["(set-logic ALL)"]
    out.append("(declare-datatypes ((L 0)) (((nil) (cons (hd L) (tl L)))))" if dt
               else "(declare-sort U 0)")
    out += [f"(declare-fun {c} () {sort})" for c in sorted(consts)]
    out += [f"(declare-fun {s} ({' '.join([sort]*n)}) {sort})" for s, n in sorted(funcs)]
    for cl in clauses:
        lits = [text[abs(l)] if l > 0 else f"(not {text[abs(l)]})" for l in cl]
        out.append(f"(assert {lits[0]})" if len(lits) == 1 else f"(assert (or {' '.join(lits)}))")
    out.append("(check-sat)")
    return "\n".join(out)

def cvc5_sat(smt2):
    """Invoke cvc5 on random formula text and return whether it is SAT."""
    slv = cvc5.Solver(); p = cvc5.InputParser(slv)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt2, "gen")
    sm = p.getSymbolManager(); res = None
    while True:
        cmd = p.nextCommand()
        if cmd.isNull(): break
        o = cmd.invoke(slv, sm)
        if o: res = o.strip()
    if res not in ("sat", "unsat"): raise RuntimeError(f"cvc5: {res!r}")
    return res == "sat"

def main():
    """Generate random CNFs and compare DPLL(T) verdicts with cvc5."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--theory", choices=["euf", "datatype"], default="euf")
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    dt = a.theory == "datatype"
    cls = DataTypeTheory if dt else EUFTheory
    rng = random.Random(a.seed); bad = 0; cnt = {"sat": 0, "unsat": 0}
    for i in range(a.n):
        am, cl = rand_cnf(rng, dt)
        smt2 = to_smt2(am, cl, dt)
        c = cvc5_sat(smt2)
        try:
            m, _ = DPLLT(am, theory_cls=cls).solve(cl)
        except Exception as e:
            print(f"[CRASH] #{i}: {type(e).__name__}: {e}\n{smt2}\n"); bad += 1; continue
        cnt["sat" if c else "unsat"] += 1
        if m != c:
            bad += 1
            print(f"[MISMATCH] #{i}: mine={'sat' if m else 'unsat'} cvc5={'sat' if c else 'unsat'}\n{smt2}\n")
            if bad >= 5: print("Stopping."); break
    print(f"theory={a.theory} n={a.n} seed={a.seed}: cvc5 sat={cnt['sat']} unsat={cnt['unsat']}")
    print("RESULT:", "everything agrees" if bad == 0 else f"{bad} problem(s)")
    raise SystemExit(1 if bad else 0)

if __name__ == "__main__":
    main()