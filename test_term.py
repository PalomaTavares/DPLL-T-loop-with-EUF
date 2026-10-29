import pytest

from datatype_term import DatatypeTermBuilder
from term import TermBuilder


def make_term(symbol, *children):
    return (symbol, tuple(children))


def test_congruence_closure_for_self_function_reference():
    builder = TermBuilder()

    a = builder.resolve(make_term("a"))
    fa = builder.resolve(make_term("f", make_term("a")))
    ffa = builder.resolve(make_term("f", make_term("f", make_term("a"))))

    builder.union(a.id, fa.id)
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


def test_datatype_builder_keeps_non_constructor_symbols_outside_congruence():
    builder = DatatypeTermBuilder({"cons"})

    builder.union(builder.resolve(("f", (("a", ()),))).id, builder.resolve(("f", (("b", ()),))).id)
    builder.propagate_congruence()

    assert builder.check_disequalities([(("a", ()), ("b", ()))]) is True
