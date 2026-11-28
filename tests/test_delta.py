from smtsolver.combination import euf_solver, adt_solver
def delta(eq=(), diseq=()): return {"equalities": list(eq), "disequalities": list(diseq)}
def v(n): return (n, ())
def cons(h, t): return ("cons", (h, t))
NIL = ("nil", ())

def test_euf_rejects_delta_diseq_when_phi1_forces_equality():
    phi1 = [(v("x"), v("z"), True)]                       # x = z
    assert euf_solver(phi1, delta(diseq=[("x", "z")])) is False
    assert euf_solver(phi1, delta(eq=[("x", "z")])) is True

def test_euf_rejects_delta_diseq_via_congruence():
    phi1 = [(v("a"), v("b"), True)]                       # a = b  =>  f(a) = f(b)
    phi1 += [(("f", (v("a"),)), v("p"), True), (("f", (v("b"),)), v("q"), True)]   # p = f(a), q = f(b)
    assert euf_solver(phi1, delta(diseq=[("p", "q")])) is False

def test_adt_rejects_delta_diseq_when_phi2_forces_equality():
    phi2 = [(v("m"), cons(v("x"), NIL), True), (v("m"), cons(v("w"), NIL), True)]
    assert adt_solver(phi2, delta(diseq=[("x", "w")])) is False
    assert adt_solver(phi2, delta(eq=[("x", "w")])) is True

def test_adt_rejects_clash_with_delta():
    phi2 = [(v("m"), cons(v("x"), NIL), True), (v("m"), NIL, True)]   # cons(x,nil) = nil : clash
    assert adt_solver(phi2, delta()) is False