def term_vars(t, out):
    """Collect all non-``nil`` leaf symbols in a term into ``out``."""
    s, ch = t
    if not ch and s != "nil":
        out.add(s)
    for c in ch:
        term_vars(c, out)


def literal_vars(lits):
    """Collect all variable leaves appearing on either side of a literal set."""
    out = set()
    for a, b, _ in lits:
        term_vars(a, out)
        term_vars(b, out)
    return out


def elem_vars(lits, var_sorts):
    """Return variables in ``lits`` whose sort is ``elem``."""
    return {x for x in literal_vars(lits) if var_sorts.get(x) == "elem"}


def vsets(inst):
    """(V_general, V_restricted) according to Theorem 3 and Corollary 2, with wit(phi2) = phi2."""
    Vg = elem_vars(inst["phi2"], inst["var_sorts"])
    Vr = Vg & elem_vars(inst["phi1"], inst["var_sorts"])
    return Vg, Vr

class PoliteCombination:
    """Enumerate variable partitions and test polite-combination arrangements.

    Each partition represents an equality partition of shared element variables.
    It becomes equalities within blocks and disequalities across blocks.
    """

    def partitions(self, items):
        """Yield every set partition of ``items`` as a list of blocks."""

        items = list(items)

        if not items:
            yield []
            return

        first = items[0]

        for partition in self.partitions(items[1:]):

            # Add first to each existing block
            for i in range(len(partition)):
                new_partition = [
                    block.copy() for block in partition
                ]

                new_partition[i].append(first)
                yield new_partition

            # Create a new block
            yield [[first]] + [
                block.copy() for block in partition
            ]

    def arrangement(self, partition):
        """Convert a variable partition into equality and disequality pairs."""

        equalities = []
        disequalities = []

        # Variables in the same block are equal
        for block in partition:
            for i in range(len(block)):
                for j in range(i + 1, len(block)):
                    equalities.append((block[i], block[j]))

        # Variables in different blocks are distinct
        for i in range(len(partition)):
            for j in range(i + 1, len(partition)):
                for x in partition[i]:
                    for y in partition[j]:
                        disequalities.append((x, y))

        return {
            "equalities": equalities,
            "disequalities": disequalities
        }

    def check_polite(
        self,
        phi1,
        phi2,
        V_general,
        V_restricted,
        mode,
        euf_solver,
        adt_solver,
        stats=None,
    ):
        """Search arrangements until both component theories accept a branch.

        The general mode uses all interface variables in ``phi2``; the restricted
        mode uses only variables shared with ``phi1``.
        """
        phi2 = list(phi2)
        V_general = set(V_general)
        V_restricted = set(V_restricted)

        # If phi2 has no element variable, introduce an identity witness.
        # The witness belongs to the general arrangement, but not to the
        # restricted arrangement because it does not occur in phi1.
        if not V_general:
            used_names = set()

            def collect_variables(term):
                symbol, children = term
                if not children and symbol != "nil":
                    used_names.add(symbol)
                for child in children:
                    collect_variables(child)

            for t1, t2, _ in phi1 + phi2:
                collect_variables(t1)
                collect_variables(t2)

            witness_name = "_polite_witness"
            suffix = 0
            while witness_name in used_names:
                suffix += 1
                witness_name = f"_polite_witness{suffix}"

            witness = (witness_name, ())
            phi2.append((witness, witness, True))
            V_general.add(witness_name)

        if mode == "general":
            variables = V_general
        elif mode == "restricted":
            variables = V_restricted
        else:
            raise ValueError("Mode must be 'general' or 'restricted'")

        arrangements_tested = 0
        euf_calls = 0
        adt_calls = 0

        for partition in self.partitions(sorted(variables)):
            delta = self.arrangement(partition)

            arrangements_tested += 1
            euf_calls += 1

            if stats is not None:
                stats["arrangements_tested"] += 1
                stats["euf_calls"] += 1

            if not euf_solver(phi1, delta):
                continue

            adt_calls += 1
            if stats is not None:
                stats["adt_calls"] += 1

            if not adt_solver(phi2, delta):
                continue

            return {
                "result": "SAT",
                "arrangements_tested": arrangements_tested,
                "euf_calls": euf_calls,
                "adt_calls": adt_calls,
            }

        return {
            "result": "UNSAT",
            "arrangements_tested": arrangements_tested,
            "euf_calls": euf_calls,
            "adt_calls": adt_calls,
        }