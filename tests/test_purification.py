from smtsolver.purification import Purification

purifier = Purification()

def var(name):
    return (name, ())


def app(symbol, *args):
    return (symbol, tuple(args))


def walk(term):
    # Yield every symbol and subterm recursively.
    symbol, children = term
    yield symbol, term

    for child in children:
        yield from walk(child)


def assert_pure(literals, theory):
    # Ensure that literals contain no symbols from the foreign theory.
    forbidden = {"f"} if theory == "adt" else {"cons", "nil"}

    for left, right, _ in literals:
        for term in (left, right):
            for symbol, _ in walk(term):
                assert symbol not in forbidden, (
                    f"Foreign symbol {symbol!r} found in {theory} literal"
                )


def test_purity_of_output():
    var_sorts = {
        "a": "elem",
        "b": "elem",
        "l": "list",
        "m": "list",
    }

    f_a = app("f", var("a"))
    mixed = app("cons", f_a, app("nil"))

    result = purifier.purify(
        [(mixed, var("m"), True)],
        var_sorts,
    )

    assert_pure(result["phi1"], "euf")
    assert_pure(result["phi2"], "adt")


def test_definitions_are_positive_and_in_phi1():
    var_sorts = {
        "a": "elem",
        "l": "list",
        "m": "list",
    }

    f_a = app("f", var("a"))
    mixed = app("cons", f_a, var("l"))

    result = purifier.purify(
        [(mixed, var("m"), True)],
        var_sorts,
    )

    definitions = [
        literal
        for literal in result["phi1"]
        if literal[0][0].startswith("_p")
    ]

    assert len(definitions) == 1

    for left, right, positive in definitions:
        assert left[0].startswith("_p")
        assert left[1] == ()
        assert positive is True
        assert right == f_a


def test_reuses_definition_for_same_subterm():
    var_sorts = {
        "a": "elem",
        "l": "list",
        "m": "list",
    }

    f_a = app("f", var("a"))

    literals = [
        (app("cons", f_a, app("nil")), var("m"), True),
        (app("cons", f_a, var("l")), var("m"), False),
    ]

    result = purifier.purify(literals, var_sorts)

    definitions = [
        literal
        for literal in result["phi1"]
        if literal[0][0].startswith("_p")
    ]

    assert len(definitions) == 1
    assert definitions[0] == (var("_p0"), f_a, True)

    assert result["phi2"] == [
        (app("cons", var("_p0"), app("nil")), var("m"), True),
        (app("cons", var("_p0"), var("l")), var("m"), False),
    ]
    assert_pure(result["phi1"], "euf")
    assert_pure(result["phi2"], "adt")


def test_no_mixed_terms():
    var_sorts = {
        "a": "elem",
        "b": "elem",
    }

    literals = [
        (app("f", var("a")), app("f", var("b")), True),
        (var("a"), var("b"), False),
    ]

    result = purifier.purify(literals, var_sorts)

    assert result["phi1"] == literals
    assert result["phi2"] == []
    assert result["var_sorts"] == var_sorts


def test_fresh_variable_avoids_name_collision():
    var_sorts = {
        "a": "elem",
        "l": "list",
        "m": "list",
        "_p0": "elem",
    }

    f_a = app("f", var("a"))
    mixed = app("cons", f_a, var("l"))

    result = purifier.purify(
        [(mixed, var("m"), True)],
        var_sorts,
    )

    assert result["phi1"] == [
        (var("_p1"), f_a, True)
    ]

    assert result["var_sorts"]["_p1"] == "elem"


def test_list_term_on_one_side_only():
    var_sorts = {
        "a": "elem",
        "m": "list",
    }

    f_a = app("f", var("a"))
    mixed = app("cons", f_a, app("nil"))

    literals = [(var("m"), mixed, True)]

    result = purifier.purify(literals, var_sorts)

    assert result["phi1"] == [
        (var("_p0"), f_a, True)
    ]

    assert result["phi2"] == [
        (var("m"), app("cons", var("_p0"), app("nil")), True)
    ]


def test_nested_lists_abstract_all_compound_heads():
    var_sorts = {
        "a": "elem",
        "b": "elem",
        "m": "list",
    }

    f_a = app("f", var("a"))
    f_b = app("f", var("b"))

    nested_list = app(
        "cons",
        f_a,
        app(
            "cons",
            f_b,
            app("nil"),
        ),
    )

    result = purifier.purify(
        [(nested_list, var("m"), True)],
        var_sorts,
    )

    assert result["phi1"] == [
        (var("_p0"), f_a, True),
        (var("_p1"), f_b, True),
    ]

    assert result["phi2"] == [
        (
            app(
                "cons",
                var("_p0"),
                app("cons", var("_p1"), app("nil")),
            ),
            var("m"),
            True,
        )
    ]

    assert result["var_sorts"]["_p0"] == "elem"
    assert result["var_sorts"]["_p1"] == "elem"
    assert_pure(result["phi1"], "euf")
    assert_pure(result["phi2"], "adt")


def test_empty_input():
    var_sorts = {"a": "elem"}

    result = purifier.purify([], var_sorts)

    assert result["phi1"] == []
    assert result["phi2"] == []
    assert result["var_sorts"] == var_sorts


def test_fresh_variables_are_added_to_var_sorts():
    var_sorts = {
        "a": "elem",
        "l": "list",
        "m": "list",
    }

    f_a = app("f", var("a"))
    mixed = app("cons", f_a, var("l"))

    result = purifier.purify(
        [(mixed, var("m"), True)],
        var_sorts,
    )

    assert result["var_sorts"]["_p0"] == "elem"
    assert "_p0" not in var_sorts
