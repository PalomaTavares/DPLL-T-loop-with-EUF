"""Create a parameterized mixed EUF/list benchmark instance.

    ``k`` sets the number of repeated groups, ``n`` adds nonshared list chains,
    ``fdepth`` controls nested ``f`` applications, and ``ldepth`` controls
    the number of list cells. ``unsat`` selects the intended conflict variant.
    """


def v(n):
    """Create a variable term named ``n``."""
    return (n, ())


def cons(h, t):
    """Create a list ``cons`` application from head ``h`` and tail ``t``."""
    return ("cons", (h, t))


def f(x):
    """Create the unary EUF application ``f(x)``."""
    return ("f", (x,))


NIL = ("nil", ())


def fpow(t, d):
    """Apply the unary function ``f`` exactly ``d`` times to ``t``."""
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
            term = NIL
            for nm in reversed(side):
                term = cons(fpow(v(nm), fdepth), term)
            lits.append((v(f"m{g}"), term, True))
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
    """Create the standard instance with shared and nonshared variables.

    ``k_shared`` repeats shared group constraints, while ``n_nonshared`` adds
    list variables that occur only in the datatype formula.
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
        phi2 += [(v(mj), cons(v(xj), NIL), True),
                 (v(mj), cons(v(wj), NIL), True)]
        phi1.append((f(v(xj)), f(v(wj)), True))
    for i in range(1, n_nonshared + 1):
        var_sorts[f"y{i}"] = "elem"
        var_sorts[f"a{i}"] = "list"
    for i in range(1, n_nonshared + 1):
        nxt = v(f"a{i+1}") if i < n_nonshared else NIL
        phi2.append((v(f"a{i}"), cons(v(f"y{i}"), nxt), True))
    return {"phi1": phi1, "phi2": phi2, "var_sorts": var_sorts,
            "literals": phi1 + phi2}