from purification import Purification
from term import TermBuilder
from datatype_term import DatatypeTermBuilder
from polite_combination import PoliteCombination
from polite_combination import vsets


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

def solve(literals, var_sorts, mode,stats=None):
    purification = Purification()
    purified = purification.purify(literals, var_sorts)

    return run_instance(purified, mode, stats=stats)

def run_instance(inst, mode, stats=None):
    Vg, Vr = vsets(inst)

    solver = PoliteCombination()

    return solver.check_polite(
        inst["phi1"],
        inst["phi2"],
        Vg,
        Vr,
        mode,
        euf_solver,
        adt_solver,
        stats=stats,
    )


def make_combined(var_sorts, mode, stats):
    if mode not in ("general", "restricted"):
        raise ValueError("Mode must be 'general' or 'restricted'")

    stats.setdefault("arrangements_tested", 0)
    stats.setdefault("euf_calls", 0)
    stats.setdefault("adt_calls", 0)

    class CombinedTheory:
        def __init__(self, atom_map):
            self.atom_map = atom_map
            self.asserted_literals = []
            self.asserted_atom_literals = []

        def assert_literal(self, lit):
            vid = abs(lit)

            if vid not in self.atom_map:
                return

            t1, t2 = self.atom_map.atoms(vid)

            self.asserted_literals.append((t1, t2, lit > 0))
            self.asserted_atom_literals.append(lit)

        def check(self):
            result = solve(
                self.asserted_literals,
                var_sorts,
                mode,
                stats=stats,
            )

            if result["result"] == "SAT":
                return True, None

            return False, list(self.asserted_atom_literals)

    return CombinedTheory