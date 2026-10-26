from term import TermBuilder
from pysat.solvers import Glucose3


class EUFTheory:
    def __init__(self, atom_map):
        self.atom_map = atom_map
        self.tb = TermBuilder()
        self.asserted_literals = []
        self.disequalities = []

    def assert_literal(self, lit):
        vid = abs(lit)
        if vid not in self.atom_map:
            return

        self.asserted_literals.append(lit)

        t1, t2 = self.atom_map.atom(vid)
        n1 = self.tb.resolve(t1)
        n2 = self.tb.resolve(t2)

        if lit > 0:
            self.tb.union(n1.id, n2.id)
        else:
            self.disequalities.append((t1, t2))

    def check(self):
        self.tb.propagate_congruence()

        for t1, t2 in self.disequalities:
            n1 = self.tb.resolve(t1)
            n2 = self.tb.resolve(t2)
            if self.tb.dsu.find(n1.id) == self.tb.dsu.find(n2.id):
                return False, list(self.asserted_literals)

        return True, None


class DPLLT:
    def __init__(self, atom_map):
        self.atom_map = atom_map

    def solve(self, clauses, num_vars=None):
        solver = Glucose3()
        if num_vars is not None:
            solver.nvars = num_vars
        for clause in clauses:
            solver.add_clause(clause)

        while True:
            if not solver.solve():
                return False, None

            model = solver.get_model()
            theory_lits = [lit for lit in model if abs(lit) in self.atom_map]

            theory = EUFTheory(self.atom_map)
            for lit in theory_lits:
                theory.assert_literal(lit)

            consistent, conflict = theory.check()
            if consistent:
                return True, model

            learned = [-lit for lit in conflict]
            solver.add_clause(learned)