
class PoliteCombination:

    def get_variable_sets(self, phi1, wit_phi2):
        vars_phi1 = set(phi1.elem_variables)
        vars_wit_phi2 = set(wit_phi2.elem_variables)

        # Theorem 3
        V_general = vars_wit_phi2

        # Corollary 2
        V_restricted = vars_phi1 & vars_wit_phi2

        return V_general, V_restricted

    def partitions(self, items):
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
        adt_solver
    ):
        
        if not V_general:
            raise ValueError(
                "phi2 must contain at least one elem variable. "
                "The identity witness requires an existing elem variable."
            )

        if mode == "general":
            V = V_general
        elif mode == "restricted":
            V = V_restricted
        else:
            raise ValueError(
                "Mode must be 'general' or 'restricted'"
            )

        arrangements_tested = 0
        euf_calls = 0
        adt_calls = 0

        for partition in self.partitions(sorted(V)):

            delta = self.arrangement(partition)
            arrangements_tested += 1

            euf_calls += 1

            if not euf_solver(phi1, delta):
                continue

            adt_calls += 1

            if not adt_solver(phi2, delta):
                continue

            return {
                "result": "SAT",
                "arrangements_tested": arrangements_tested,
                "euf_calls": euf_calls,
                "adt_calls": adt_calls
            }

        return {
            "result": "UNSAT",
            "arrangements_tested": arrangements_tested,
            "euf_calls": euf_calls,
            "adt_calls": adt_calls
        }
