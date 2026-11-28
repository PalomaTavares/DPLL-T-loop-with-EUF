import cvc5
from polite_combination import vsets


def v(n):             return (n, ())
def cons(h, t):       return ("cons", (h, t))
def f(x):             return ("f", (x,))
NIL = ("nil", ())


def fpow(t, d):
    for _ in range(d):
        t = f(t)
    return t


def make_mixed_instance(k, n, fdepth, ldepth, unsat=True):
    """Mixed terms. fdepth: nesting of f; ldepth: cons cells per list."""
    var_sorts, lits = {}, []
    for g in range(1, k + 1):
        xs = [f"x{g}_{i}" for i in range(1, ldepth + 1)]
        ws = [f"w{g}_{i}" for i in range(1, ldepth + 1)]
        for nm in xs + ws:
            var_sorts[nm] = "elem"
        var_sorts[f"m{g}"] = "list"
        for side in (xs, ws):
            t = NIL
            for nm in reversed(side):
                t = cons(fpow(v(nm), fdepth), t)
            lits.append((v(f"m{g}"), t, True))
        a = fpow(v(xs[0]), fdepth)
        b = fpow(v(ws[0]), fdepth)
        lits.append((a, b, (g != 1) or (not unsat)))
    for i in range(1, n + 1):
        var_sorts[f"y{i}"] = "elem"
        var_sorts[f"a{i}"] = "list"
    for i in range(1, n + 1):
        nxt = v(f"a{i+1}") if i < n else NIL
        lits.append((v(f"a{i}"), cons(v(f"y{i}"), nxt), True))
    return {"literals": lits, "var_sorts": var_sorts}


def make_instance(n_nonshared, unsat=True, k_shared=1):
    var_sorts = {"x": "elem", "w": "elem", "m": "list"}
    phi2 = [(v("m"), cons(v("x"), NIL), True),
            (v("m"), cons(v("w"), NIL), True)]
    phi1 = []
    if unsat:
        phi1.append((f(v("x")), f(v("w")), False))
    else:
        var_sorts["z"] = "elem"
        phi1.append((f(v("x")), f(v("z")), False))
    for j in range(2, k_shared + 1):
        xj, wj, mj = f"x{j}", f"w{j}", f"m{j}"
        var_sorts.update({xj: "elem", wj: "elem", mj: "list"})
        phi2 += [(v(mj), cons(v(xj), NIL), True), (v(mj), cons(v(wj), NIL), True)]
        phi1.append((f(v(xj)), f(v(wj)), True))
    for i in range(1, n_nonshared + 1):
        var_sorts[f"y{i}"] = "elem"
        var_sorts[f"a{i}"] = "list"
    for i in range(1, n_nonshared + 1):
        nxt = v(f"a{i+1}") if i < n_nonshared else NIL
        phi2.append((v(f"a{i}"), cons(v(f"y{i}"), nxt), True))
    return {"phi1": phi1, "phi2": phi2, "var_sorts": var_sorts,
            "literals": phi1 + phi2}


def _smt(t):
    s, ch = t
    return s if not ch else f"({s} {' '.join(_smt(c) for c in ch)})"


def lit(l):
    a, b, pos = l
    e = f"(= {_smt(a)} {_smt(b)})"
    return e if pos else f"(not {e})"


def to_smt2(inst):
    sort = {"elem": "E", "list": "L"}
    out = ["(set-logic ALL)", "(declare-sort E 0)",
           "(declare-datatypes ((L 0)) (((nil) (cons (hd E) (tl L)))))",
           "(declare-fun f (E) E)"]
    out += [f"(declare-fun {n} () {sort[s]})" for n, s in sorted(inst["var_sorts"].items())]
    lits = inst.get("literals") or (inst["phi1"] + inst["phi2"])
    out += [f"(assert {lit(l)})" for l in lits]
    out.append("(check-sat)")
    return "\n".join(out)


def cvc5_sat(inst):
    slv = cvc5.Solver()
    p = cvc5.InputParser(slv)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, to_smt2(inst), "inst")
    sm = p.getSymbolManager(); res = None
    while True:
        cmd = p.nextCommand()
        if cmd.isNull(): break
        o = cmd.invoke(slv, sm)
        if o: res = o.strip()
    assert res in ("sat", "unsat"), res
    return res == "sat"


def bell(n):
    row = [1]
    for _ in range(n):
        nxt = [row[-1]]
        for x in row: nxt.append(nxt[-1] + x)
        row = nxt
    return row[0]


if __name__ == "__main__":
    print("Familia UNSAT: arranjos que cada back-end precisa enumerar (analitico = Bell) e veredito do cvc5")
    print(f"{'k':>2} {'n':>2} {'|Vg|':>5} {'|Vr|':>5} {'Bell(Vg)':>12} {'Bell(Vr)':>10} {'razao':>9}  cvc5(unsat) cvc5(sat)")
    for k in (1, 2, 3, 4):
        for n in (0, 2, 4, 6):
            u, sa = make_instance(n, True, k), make_instance(n, False, k)
            Vg, Vr = vsets(u)
            ru, rs = cvc5_sat(u), cvc5_sat(sa)
            assert ru is False and rs is True, (k, n, ru, rs)      # as familias fazem o que dizem
            print(f"{k:>2} {n:>2} {len(Vg):>5} {len(Vr):>5} {bell(len(Vg)):>12} {bell(len(Vr)):>10} "
                  f"{bell(len(Vg))/bell(len(Vr)):>9.1f}  {'unsat':>11} {'sat':>9}")