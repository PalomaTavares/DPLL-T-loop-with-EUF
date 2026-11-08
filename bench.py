"""
Instancias sinteticas ja PURIFICADAS (inspiradas no Exemplo 9 do JAR 2023) +
oraculo cvc5 para a combinacao EUF + listas (sort elem compartilhado, sort list so dos datatypes).

Formato de uma instancia (dict):
  phi1:      lista de (t1, t2, positivo)   -- literais EUF (so sort elem)
  phi2:      lista de (t1, t2, positivo)   -- literais de datatypes (cons/nil)
  var_sorts: {"x": "elem", "m": "list", ...}   -- SO variaveis
Termo = (simbolo, (filhos...)); ex.: ("cons", (("x", ()), ("nil", ())))
Assinatura fixa: f: elem->elem ; cons: elem x list -> list ; nil: list

Familia (parametros: n_nonshared = quantas variaveis y_i so aparecem em phi2):
  phi2:  m = cons(x, nil)  ,  m = cons(w, nil)       (injetividade forca x = w)
         a_i = cons(y_i, a_{i+1})  (i = 1..n, a_{n+1} = nil)      <- enchimento nao compartilhado
  phi1:  UNSAT:  f(x) != f(w)   (so e' insatisfativel porque os datatypes forcam x = w)
         SAT:    f(x) != f(z)   (z e' livre)
  Compartilhadas (aparecem nos dois lados): UNSAT -> {x, w} ; SAT -> {x}
  V geral (Teorema 3)    = variaveis elem de wit(phi2) = phi2 (inclui todos os y_i)
  V restrito (Cor. 2)    = V geral INTERSECAO variaveis elem de phi1
"""
import cvc5


def v(n):             return (n, ())
def cons(h, t):       return ("cons", (h, t))
def f(x):             return ("f", (x,))
NIL = ("nil", ())


def make_instance(n_nonshared, unsat=True, k_shared=1):
    """k_shared = numero de GRUPOS compartilhados. Cada grupo j forca x_j = w_j via injetividade
    (m_j = cons(x_j,nil) = cons(w_j,nil)) e aparece em phi1, logo x_j e w_j sao compartilhadas.
      grupo 1:  UNSAT -> phi1 tem f(x) != f(w)   (conflito com x = w)
                SAT   -> phi1 tem f(x) != f(z)   (z livre, so em phi1)
      grupos j>=2: phi1 tem f(x_j) = f(w_j)  (consistente; so serve para tornar x_j, w_j compartilhadas)
    k_shared=1 reproduz exatamente a familia anterior.
    Compartilhadas: UNSAT -> 2k variaveis ; SAT -> 2k - 1 (z nao esta em phi2).
    """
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
    return {"phi1": phi1, "phi2": phi2, "var_sorts": var_sorts}


def vsets(inst):
    """(V_geral, V_restrito) segundo o Teorema 3 e o Corolario 2, com wit(phi2) = phi2."""
    Vg = elem_vars(inst["phi2"], inst["var_sorts"])
    Vr = Vg & elem_vars(inst["phi1"], inst["var_sorts"])
    return Vg, Vr


def _smt(t):
    s, ch = t
    return s if not ch else f"({s} {' '.join(_smt(c) for c in ch)})"


def _lit(l):
    a, b, pos = l
    e = f"(= {_smt(a)} {_smt(b)})"
    return e if pos else f"(not {e})"


def to_smt2(inst):
    sort = {"elem": "E", "list": "L"}
    out = ["(set-logic ALL)", "(declare-sort E 0)",
           "(declare-datatypes ((L 0)) (((nil) (cons (hd E) (tl L)))))",
           "(declare-fun f (E) E)"]
    out += [f"(declare-fun {n} () {sort[s]})" for n, s in sorted(inst["var_sorts"].items())]
    out += [f"(assert {_lit(l)})" for l in inst["phi1"] + inst["phi2"]]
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


def term_vars(t, out):
    s, ch = t
    if not ch and s != "nil": out.add(s)
    for c in ch: term_vars(c, out)


def literal_vars(lits):
    out = set()
    for a, b, _ in lits:
        term_vars(a, out); term_vars(b, out)
    return out


def elem_vars(lits, var_sorts):
    return {x for x in literal_vars(lits) if var_sorts[x] == "elem"}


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