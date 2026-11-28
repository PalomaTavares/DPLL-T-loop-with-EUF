from .terms import TermBuilder, DatatypeTermBuilder
from pysat.solvers import Glucose3
from .combination import make_combined

class EUFTheory:
    """Incremental theory checker for equalities and disequalities in EUF.

    Asserted literals update one congruence-closure term builder. ``check``
    propagates congruence and rejects assignments that imply a disequality.
    """

    def __init__(self, atom_map):
        self.atom_map = atom_map
        self.tb = TermBuilder()
        self.asserted_literals = []
        self.disequalities = []

    def assert_literal(self, lit):
        """Apply one positive or negative equality atom to the EUF builder."""
        vid = abs(lit)
        if vid not in self.atom_map:
            return

        self.asserted_literals.append(lit)

        t1, t2 = self.atom_map.atoms(vid)
        n1 = self.tb.resolve(t1)
        n2 = self.tb.resolve(t2)

        if lit > 0:
            self.tb.union(n1.id, n2.id)
        else:
            self.disequalities.append((t1, t2))

    def check(self):
        """Return consistency and the asserted literals for a conflict."""
        self.tb.propagate_congruence()

        for t1, t2 in self.disequalities:
            n1 = self.tb.resolve(t1)
            n2 = self.tb.resolve(t2)
            if self.tb.dsu.find(n1.id) == self.tb.dsu.find(n2.id):
                return False, list(self.asserted_literals)

        return True, None


class DataTypeTheory:
    """Incremental theory checker for the minimal ``cons``/``nil`` datatype.

    It combines congruence closure with constructor injectivity, clashes,
    and occurs-check cycles.
    """

    def __init__(self, atom_map):
        self.atom_map = atom_map
        self.tb = DatatypeTermBuilder({"cons", "nil"})
        self.asserted_literals = []
        self.disequalities = []

    def assert_literal(self, lit):
        """Apply one equality atom to the datatype congruence builder."""
        vid = abs(lit)
        if vid not in self.atom_map:
            return

        self.asserted_literals.append(lit)

        t1, t2 = self.atom_map.atoms(vid)
        n1 = self.tb.resolve(t1)
        n2 = self.tb.resolve(t2)

        if lit > 0:
            self.tb.union(n1.id, n2.id)
        else:
            self.disequalities.append((t1, t2))

    def check(self):
        consistent, _ = self.tb.check()
        if not consistent:
            return False, list(self.asserted_literals)

        for t1, t2 in self.disequalities:
            n1 = self.tb.resolve(t1)
            n2 = self.tb.resolve(t2)
            if self.tb.dsu.find(n1.id) == self.tb.dsu.find(n2.id):
                return False, list(self.asserted_literals)

        return True, None


DatatypeTheory = DataTypeTheory


class DPLLT:
    """Run a SAT DPLL loop with lazy theory-consistency checking.

    Unsatisfiable theory models trigger conflict clauses, while accepted
    models contain the theory atoms selected by the SAT solver.
    """

    def __init__(self, atom_map, theory_class=None, theory_cls=None):
        self.atom_map = atom_map
        if theory_class is None:
            theory_class = theory_cls
        if theory_class is None:
            theory_class = EUFTheory
        self.theory_class = theory_class

    def solve(self, clauses, num_vars=None):
        """Search SAT models and reject models inconsistent with the theory.

        Unsatisfiable theory assignments are learned as conflict clauses.
        """
        solver = Glucose3()
        for clause in clauses:
            solver.add_clause(clause)

        while True:
            if not solver.solve():
                return False, None

            model = solver.get_model()
            theory_lits = [lit for lit in model if abs(lit) in self.atom_map]

            theory = self.theory_class(self.atom_map)
            for lit in theory_lits:
                theory.assert_literal(lit)

            consistent, conflict = theory.check()
            if consistent:
                return True, model

            learned = [-lit for lit in conflict]
            solver.add_clause(learned)