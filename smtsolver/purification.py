class Purification:

    def purify(self, literals, var_sorts):
        phi1 = []
        phi2 = []

        purified = {}
        definitions = []
        next_id = 0

        var_sorts = dict(var_sorts)

        def has_children(term):
            return bool(term[1])

        def is_list_term(term):
            symbol, children = term

            if symbol in ("cons", "nil"):
                return True

            if not children and var_sorts.get(symbol) == "list":
                return True

            return False

        def purify_list_term(term):
            nonlocal next_id

            symbol, children = term

            # Variables and nil are left unchanged.
            if not children or symbol == "nil":
                return term

            # Recursively purify list constructors.
            if symbol == "cons":
                head, tail = children

                # Abstract only compound element terms.
                if has_children(head):
                    if head not in purified:
                        # Avoid collisions with existing variable names.
                        while True:
                            name = f"_p{next_id}"
                            next_id += 1

                            if name not in var_sorts:
                                break

                        fresh_var = (name, ())
                        purified[head] = fresh_var
                        var_sorts[name] = "elem"

                        definitions.append((fresh_var, head, True))

                    head = purified[head]

                tail = purify_list_term(tail)

                return ("cons", (head, tail))

            return term

        for t1, t2, positive in literals:
            if is_list_term(t1) or is_list_term(t2):
                t1 = purify_list_term(t1)
                t2 = purify_list_term(t2)

                phi2.append((t1, t2, positive))
            else:
                phi1.append((t1, t2, positive))

        # Add positive EUF definitions.
        phi1.extend(definitions)

        return {
            "phi1": phi1,
            "phi2": phi2,
            "var_sorts": var_sorts,
        }