import cvc5


def _smt(term):
    """Serialize one tuple term as an SMT-LIB S-expression."""
    symbol, children = term
    return symbol if not children else f"({symbol} {' '.join(_smt(child) for child in children)})"


def lit(literal):
    """Serialize a positive equality or negative disequality literal."""
    left, right, positive = literal
    equation = f"(= {_smt(left)} {_smt(right)})"
    return equation if positive else f"(not {equation})"


def to_smt2(instance):
    """Encode a benchmark instance as a complete SMT-LIB2 formula."""
    sort = {"elem": "E", "list": "L"}
    output = ["(set-logic ALL)", "(declare-sort E 0)",
              "(declare-datatypes ((L 0)) (((nil) (cons (hd E) (tl L)))))",
              "(declare-fun f (E) E)"]
    output += [f"(declare-fun {name} () {sort[sort_name]})"
               for name, sort_name in sorted(instance["var_sorts"].items())]
    literals = instance.get("literals") or (instance["phi1"] + instance["phi2"])
    output += [f"(assert {lit(item)})" for item in literals]
    output.append("(check-sat)")
    return "\n".join(output)


def cvc5_sat(instance):
    """Run cvc5 on an instance and return whether its result is SAT."""
    solver = cvc5.Solver()
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, to_smt2(instance), "instance")
    symbols = parser.getSymbolManager()
    result = None
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        output = command.invoke(solver, symbols)
        if output:
            result = output.strip()
    assert result in ("sat", "unsat"), result
    return result == "sat"