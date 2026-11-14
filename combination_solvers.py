from purification import Purification
from term import TermBuilder
from datatype_term import DatatypeTermBuilder
from polite_combination import PoliteCombination
from bench import vsets


def euf_solver(phi1, delta):
    builder = TermBuilder()

    # resolving all literals
    resolved_literals = []
    
    for t1, t2, positive in phi1:
        n1 = builder.resolve(t1)
        n2 = builder.resolve(t2)
        resolved_literals.append((n1, n2, positive))
         
    resolved_equalities = []
    resolved_disequalities = []
       
    for x, y in delta["equalities"]:
        n1 = builder.resolve((x, ()))
        n2 = builder.resolve((y, ()))
        resolved_equalities.append((n1, n2))
    
    for x, y in delta["disequalities"]:
        n1 = builder.resolve((x, ()))
        n2 = builder.resolve((y, ()))
        resolved_disequalities.append((n1, n2))
        
    disequalities = []

    for n1, n2, positive in resolved_literals:
        if positive:
            builder.union(n1.id, n2.id)
        else:
            disequalities.append((n1, n2))

    for n1, n2 in resolved_equalities:
        builder.union(n1.id, n2.id)

    builder.propagate_congruence()
    
    if any(
        builder.dsu.find(n1.id) == builder.dsu.find(n2.id)
        for n1, n2 in disequalities
    ):
        return False

    if any(
            builder.dsu.find(n1.id) == builder.dsu.find(n2.id)
            for n1, n2 in resolved_disequalities
        ):
            return False

    return True

def adt_solver(phi2, delta):
    builder = DatatypeTermBuilder({"cons", "nil"})
    resolved_literals = []
    
    #prosseing literals from datatypes
    for t1, t2, positive in phi2:
        n1 = builder.resolve(t1)
        n2 = builder.resolve(t2)
        resolved_literals.append((n1, n2, positive))

    resolved_equalities = []
    resolved_disequalities = []
            
    # apply equalities
    for x, y in delta["equalities"]:
        n1 = builder.resolve((x, ()))
        n2 = builder.resolve((y, ()))
        resolved_equalities.append((n1, n2))

    for x, y in delta["disequalities"]:
        n1 = builder.resolve((x, ()))
        n2 = builder.resolve((y, ()))
        resolved_disequalities.append((n1, n2))

    disequalities = []

    for n1, n2, positive in resolved_literals:
        if positive:
            builder.union(n1.id, n2.id)
        else:
            disequalities.append((n1, n2))

    for n1, n2 in resolved_equalities:
        builder.union(n1.id, n2.id)

    consistent, _ = builder.check()

    if not consistent:
        return False

    if any(
        builder.dsu.find(n1.id) == builder.dsu.find(n2.id)
        for n1, n2 in disequalities
    ):
        return False

    if any(
        builder.dsu.find(n1.id) == builder.dsu.find(n2.id)
        for n1, n2 in resolved_disequalities
    ):
        return False

    return True

def solve(literals, var_sorts, mode):
    purification = Purification()

    purified = purification.purify(literals, var_sorts)

    return run_instance(purified, mode)

def run_instance(inst, mode):
    Vg, Vr = vsets(inst)

    solver = PoliteCombination()

    return solver.check_polite(
        inst["phi1"],
        inst["phi2"],
        Vg,
        Vr,
        mode,
        euf_solver,
        adt_solver
    )
