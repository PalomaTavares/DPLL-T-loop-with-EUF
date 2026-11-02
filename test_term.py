import pytest

from datatype_term import DatatypeTermBuilder
from term import TermBuilder


def make_term(symbol, *children):
    return (symbol, tuple(children))

def eq(builder, left, right):
    left_id = left.id if hasattr(left, "id") else builder.resolve(left).id
    right_id = right.id if hasattr(right, "id") else builder.resolve(right).id
    builder.union(left_id, right_id)


@pytest.mark.parametrize(
    "name,left,right,expected_consistent,expected_reason",
    [
        ("check_plain_equality", ("a", ()), ("b", ()), True, None),
        ("check_clash_direct", ("cons", (("a", ()), ("b", ()))), ("nil", ()), False, "clash"),
        ("check_cycle", ("x", ()), ("cons", (("a", ()), ("x", ())),), False, "cycle"),
        (
            "check_clash_via_injectivity",
            ("cons", (("a", ()), ("nil", ()))),
            ("cons", (("b", ()), ("cons", (("c", ()), ("d", ())))),),
            False,
            "clash",
        ),
        ("check_same_constructor_ok", ("cons", (("a", ()), ("b", ()))), ("cons", (("c", ()), ("d", ()))), True, None),
    ],
)
def test_datatype_consistency_cases(name, left, right, expected_consistent, expected_reason):
    builder = DatatypeTermBuilder({"cons", "nil"})

    left_term = builder.resolve(left)
    right_term = builder.resolve(right)
    eq(builder, left_term, right_term)

    consistent, got_reason = builder.check()

    assert consistent is expected_consistent
    assert got_reason == expected_reason


def test_congruence_closure_for_self_function_reference():
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    fa = builder.resolve(make_term("f", make_term("a")))
    ffa = builder.resolve(make_term("f", make_term("f", make_term("a"))))

    eq(builder, a, fa)
    builder.propagate_congruence()

    assert builder.dsu.find(a.id) == builder.dsu.find(fa.id)
    assert builder.dsu.find(a.id) == builder.dsu.find(ffa.id)


def test_congruence_closure_for_equal_inputs_on_unary_functions():
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    fa = builder.resolve(make_term("f", make_term("a")))
    fb = builder.resolve(make_term("f", make_term("b")))

    builder.union(a.id, b.id)
    builder.propagate_congruence()

    assert builder.dsu.find(fa.id) == builder.dsu.find(fb.id)


def test_congruence_closure_after_rank_1_union_regression():
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    fa = builder.resolve(make_term("f", make_term("a")))
    fb = builder.resolve(make_term("f", make_term("b")))
    fc = builder.resolve(make_term("f", make_term("c")))

    builder.union(b.id, c.id)
    assert builder.dsu.rank[builder.dsu.find(b.id)] == 1   # classe {b,c} tem rank 1
    assert builder.dsu.rank[builder.dsu.find(a.id)] == 0   # a continua sozinho
    builder.union(a.id, b.id)
    builder.propagate_congruence()

    assert builder.dsu.find(fa.id) == builder.dsu.find(fb.id)
    assert builder.dsu.find(fb.id) == builder.dsu.find(fc.id)


def test_datatype_cycle_regression_from_euf_contamination():
    builder = DatatypeTermBuilder({"cons", "nil"})

    b = builder.resolve(make_term("b"))
    nil = builder.resolve(make_term("nil"))
    fb = builder.resolve(make_term("f", make_term("b")))
    cons_nil_fb = builder.resolve(make_term("cons", make_term("nil"), make_term("f", make_term("b"))))

    builder.union(b.id, cons_nil_fb.id)
    builder.union(fb.id, b.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is True


def test_datatype_cycle_regression_from_cvc5_case():
    builder = DatatypeTermBuilder({"cons", "nil"})

    b = builder.resolve(make_term("b"))
    nil = builder.resolve(make_term("nil"))
    fb = builder.resolve(make_term("f", make_term("b")))
    cons_nil_fb = builder.resolve(make_term("cons", make_term("nil"), make_term("f", make_term("b"))))

    eq(builder, b, cons_nil_fb)
    eq(builder, fb, b)

    assert builder.check() == (False, "cycle")


def test_congruence_closure_for_equal_pairs_on_binary_functions():
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    fac = builder.resolve(make_term("f", make_term("a"), make_term("c")))
    fbd = builder.resolve(make_term("f", make_term("b"), make_term("d")))

    builder.union(a.id, b.id)
    builder.union(c.id, d.id)
    builder.propagate_congruence()

    assert builder.dsu.find(fac.id) == builder.dsu.find(fbd.id)


@pytest.mark.parametrize("swap", [False, True])
def test_use_list_merge_preserves_parents_for_singleton_root_regression(swap):
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("g", make_term("a")))
    c = builder.resolve(make_term("h", make_term("a")))

    assert builder.use_list[a.id] == {b.id, c.id}

    if swap:
        builder.union(b.id, a.id)
    else:
        builder.union(a.id, b.id)
    builder.propagate_congruence()

    root = builder.dsu.find(a.id)
    assert root == builder.dsu.find(b.id)
    assert b.id in builder.use_list[root]
    assert c.id in builder.use_list[root]


def test_injectivity_direct_constructors():
    builder = DatatypeTermBuilder({"cons"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    cons_ab = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    cons_cd = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    builder.union(cons_ab.id, cons_cd.id)
    builder.propagate_congruence()

    assert builder.dsu.find(a.id) == builder.dsu.find(c.id)
    assert builder.dsu.find(b.id) == builder.dsu.find(d.id)


def test_injectivity_via_variable_binding():
    builder = DatatypeTermBuilder({"cons"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    x = builder.resolve(make_term("x"))
    cons_ab = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    cons_cd = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    builder.union(cons_ab.id, x.id)
    builder.union(x.id, cons_cd.id)
    builder.propagate_congruence()

    assert builder.dsu.find(a.id) == builder.dsu.find(c.id)
    assert builder.dsu.find(b.id) == builder.dsu.find(d.id)


def test_injectivity_nested_constructors():
    builder = DatatypeTermBuilder({"cons"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    e = builder.resolve(make_term("e"))
    g = builder.resolve(make_term("g"))
    left = builder.resolve(make_term("cons", make_term("a"), make_term("cons", make_term("b"), make_term("c"))))
    right = builder.resolve(make_term("cons", make_term("d"), make_term("cons", make_term("e"), make_term("g"))))

    builder.union(left.id, right.id)
    builder.propagate_congruence()

    assert builder.dsu.find(a.id) == builder.dsu.find(d.id)
    assert builder.dsu.find(b.id) == builder.dsu.find(e.id)
    assert builder.dsu.find(c.id) == builder.dsu.find(g.id)


def test_clash_via_variable():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    x = builder.resolve(make_term("x"))
    cons_ab = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    nil = builder.resolve(make_term("nil"))

    a_id = a.id
    b_id = b.id
    x_id = x.id
    cons_ab_id = cons_ab.id
    nil_id = nil.id

    builder.union(x_id, cons_ab_id)
    builder.union(x_id, nil_id)
    builder.propagate_congruence()

    assert builder.dsu.find(a_id) != builder.dsu.find(b_id)
    assert builder.has_constructor_clash() is True


def test_clash_via_injectivity():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    nil = builder.resolve(make_term("nil"))
    cons_a_nil = builder.resolve(make_term("cons", make_term("a"), make_term("nil")))
    cons_b_cd = builder.resolve(make_term("cons", make_term("b"), make_term("cons", make_term("c"), make_term("d"))))
    cons_cd = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    a_id = a.id
    b_id = b.id
    nil_id = nil.id
    cons_a_nil_id = cons_a_nil.id
    cons_b_cd_id = cons_b_cd.id
    cons_cd_id = cons_cd.id

    builder.union(cons_a_nil_id, cons_b_cd_id)
    builder.propagate_congruence()

    assert builder.dsu.find(a_id) == builder.dsu.find(b_id)
    assert builder.dsu.find(nil_id) == builder.dsu.find(cons_cd_id)
    assert builder.has_constructor_clash() is True


def test_same_constructor_no_clash():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    left = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    right = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    a_id = a.id
    b_id = b.id
    c_id = c.id
    d_id = d.id
    left_id = left.id
    right_id = right.id

    builder.union(left_id, right_id)
    builder.propagate_congruence()

    assert builder.dsu.find(a_id) == builder.dsu.find(c_id)
    assert builder.dsu.find(b_id) == builder.dsu.find(d_id)
    assert builder.has_constructor_clash() is False


def test_non_constructor_vs_nil_no_clash():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    fa = builder.resolve(make_term("f", make_term("a")))
    nil = builder.resolve(make_term("nil"))

    fa_id = fa.id
    nil_id = nil.id

    builder.union(fa_id, nil_id)
    builder.propagate_congruence()

    assert builder.has_constructor_clash() is False
    assert builder.dsu.find(fa_id) == builder.dsu.find(nil_id)


def test_no_overmerge():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    left = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    right = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    a_id = a.id
    b_id = b.id
    c_id = c.id
    d_id = d.id
    left_id = left.id
    right_id = right.id

    builder.union(left_id, right_id)
    builder.propagate_congruence()

    assert builder.dsu.find(a_id) == builder.dsu.find(c_id)
    assert builder.dsu.find(b_id) == builder.dsu.find(d_id)
    assert builder.dsu.find(a_id) != builder.dsu.find(b_id)
    assert builder.dsu.find(a_id) != builder.dsu.find(d_id)
    assert builder.dsu.find(c_id) != builder.dsu.find(b_id)
    assert builder.dsu.find(c_id) != builder.dsu.find(d_id)


@pytest.mark.parametrize("constructors", [set(), {"cons"}, {"cons", "nil"}])
def test_euf_congruence_in_subclass(constructors):
    builder = DatatypeTermBuilder(constructors)

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    fa = builder.resolve(make_term("f", make_term("a")))
    fb = builder.resolve(make_term("f", make_term("b")))

    a_id = a.id
    b_id = b.id
    fa_id = fa.id
    fb_id = fb.id

    builder.union(a_id, b_id)
    builder.propagate_congruence()

    assert builder.dsu.find(fa_id) == builder.dsu.find(fb_id)


def test_injectivity_after_congruence_chain():
    builder = DatatypeTermBuilder({"cons", "nil"})

    a = builder.resolve(make_term("a"))
    b = builder.resolve(make_term("b"))
    c = builder.resolve(make_term("c"))
    d = builder.resolve(make_term("d"))
    e = builder.resolve(make_term("e"))
    fa_term = make_term("f", make_term("a"))
    fb_term = make_term("f", make_term("b"))
    fa = builder.resolve(fa_term)
    fb = builder.resolve(fb_term)
    cons_fa_c = builder.resolve(make_term("cons", fa_term, make_term("c")))
    cons_d_e = builder.resolve(make_term("cons", make_term("d"), make_term("e")))

    a_id = a.id
    b_id = b.id
    d_id = d.id
    fa_id = fa.id
    fb_id = fb.id
    cons_fa_c_id = cons_fa_c.id
    cons_d_e_id = cons_d_e.id

    builder.union(cons_fa_c_id, cons_d_e_id)
    builder.union(a_id, b_id)
    builder.propagate_congruence()

    assert builder.dsu.find(fa_id) == builder.dsu.find(d_id)
    assert builder.dsu.find(fb_id) == builder.dsu.find(d_id)


def test_has_cycle_two_nodes_in_loop():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    y = builder.resolve(make_term("y"))
    cons_a_y = builder.resolve(make_term("cons", make_term("a"), make_term("y")))
    cons_b_x = builder.resolve(make_term("cons", make_term("b"), make_term("x")))

    builder.union(x.id, cons_a_y.id)
    builder.union(y.id, cons_b_x.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is True


def test_has_cycle_nested_self_reference():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    outer = builder.resolve(make_term("cons", make_term("a"), make_term("cons", make_term("b"), make_term("x"))))

    builder.union(x.id, outer.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is True


def test_has_cycle_after_injectivity():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    y = builder.resolve(make_term("y"))
    cons_a_x = builder.resolve(make_term("cons", make_term("a"), make_term("x")))
    cons_b_y = builder.resolve(make_term("cons", make_term("b"), make_term("y")))
    cons_c_x = builder.resolve(make_term("cons", make_term("c"), make_term("x")))

    builder.union(cons_a_x.id, cons_b_y.id)
    builder.propagate_congruence()

    assert builder.dsu.find(x.id) == builder.dsu.find(y.id)

    builder.union(y.id, cons_c_x.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is True


def test_has_cycle_no_cycle_nil():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    cell = builder.resolve(make_term("cons", make_term("a"), make_term("nil")))

    builder.union(x.id, cell.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is False


def test_has_cycle_no_cycle_chain():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    y = builder.resolve(make_term("y"))
    cons_a_y = builder.resolve(make_term("cons", make_term("a"), make_term("y")))
    cons_b_nil = builder.resolve(make_term("cons", make_term("b"), make_term("nil")))

    builder.union(x.id, cons_a_y.id)
    builder.union(y.id, cons_b_nil.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is False


def test_has_cycle_no_cycle_non_constructor():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    f_x = builder.resolve(make_term("f", make_term("x")))

    builder.union(x.id, f_x.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is False


def test_has_cycle_no_cycle_diamond():
    builder = DatatypeTermBuilder({"cons", "nil"})

    left = builder.resolve(make_term("cons", make_term("a"), make_term("b")))
    right = builder.resolve(make_term("cons", make_term("c"), make_term("d")))

    builder.union(left.id, right.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is False


def test_has_cycle_no_cycle_shared_subterm():
    builder = DatatypeTermBuilder({"cons", "nil"})

    x = builder.resolve(make_term("x"))
    y = builder.resolve(make_term("y"))
    z = builder.resolve(make_term("z"))
    w = builder.resolve(make_term("w"))
    cons_a_y = builder.resolve(make_term("cons", make_term("a"), make_term("y")))
    cons_b_y = builder.resolve(make_term("cons", make_term("b"), make_term("y")))
    cons_x_z = builder.resolve(make_term("cons", make_term("x"), make_term("z")))

    builder.union(x.id, cons_a_y.id)
    builder.union(z.id, cons_b_y.id)
    builder.union(w.id, cons_x_z.id)
    builder.propagate_congruence()

    assert builder.has_cycle() is False


@pytest.mark.parametrize("constructors", [set(), {"cons"}])
def test_datatype_builder_keeps_non_constructor_symbols_outside_congruence(constructors):
    builder = DatatypeTermBuilder(constructors)

    builder.union(builder.resolve(("f", (("a", ()),))).id, builder.resolve(("f", (("b", ()),))).id)
    builder.propagate_congruence()

    assert builder.check_disequalities([(("a", ()), ("b", ()))]) is True