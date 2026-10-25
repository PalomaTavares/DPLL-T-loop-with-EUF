from term import TermBuilder
from pysat.solvers import Glucose3


class EUFTheory:
    def __init__(self, atom_map):
        self.atom_map = atom_map
        self.tb = TermBuilder()
        self.assumptions = []

    def push(self):
        self.tb.push()
        self.assumptions.append(None)

    def pop(self):
        self.tb.pop()
        while self.assumptions and self.assumptions[-1] is not None:
            self.assumptions.pop()
        if self.assumptions:
            self.assumptions.pop()

    def assert_literal(self, lit):
        vid = abs(lit)
        if vid not in self.atom_map:
            return True
        t1, t2 = self.atom_map.atom(vid)
        n1 = self.tb.resolve(t1)
        n2 = self.tb.resolve(t2)

        if lit > 0:
            self.tb.union(n1.id, n2.id, frozenset([lit]))
            self.tb.propagate_congruence()
            self.assumptions.append(lit)
        else:
            self.assumptions.append(lit)
        return True

    def check(self):
        diseqs = []
        for lit in self.assumptions:
            if lit is not None and lit < 0:
                vid = abs(lit)
                t1, t2 = self.atom_map.atom(vid)
                diseqs.append((t1, t2, lit))
        return self.tb.check_disequalities(diseqs)


class DPLLT:
    def __init__(self, atom_map):
        self.atom_map = atom_map

    def solve(self, clauses):
        solver = Glucose3()
        for c in clauses:
            solver.add_clause(c)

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