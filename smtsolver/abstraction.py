class AtomMap:
    """Assign stable SAT literal identifiers to unordered equality atoms.

    The maps connect canonical term-pair keys, integer atom identifiers, and
    original term tuples. Reversing equalities uses a set-like key so (a, b)
    and (b, a) represent the same atom.
    """

    def __init__(self):
        self._atom_to_id = {}
        self._id_to_atom = {}
        self._id_to_terms = {}
        self._next_id = 1

    @staticmethod
    def term_key(term):
        """Convert a nested term tuple into a hashable structural key."""
        symbol, children = term
        return (symbol, tuple(AtomMap.term_key(child) for child in children))

    def atom_of(self, term1, term2):
        """Return the existing or new integer atom for an equality pair."""
        key1 = self.term_key(term1)
        key2 = self.term_key(term2)
        key = frozenset((key1, key2))

        if key in self._atom_to_id:
            return self._atom_to_id[key]

        vid = self._next_id
        self._next_id += 1
        self._atom_to_id[key] = vid
        self._id_to_atom[vid] = (key1, key2)
        self._id_to_terms[vid] = (term1, term2)
        return vid

    def atom_of_terms(self, term1, term2):
        """Alias for ``atom_of`` used when naming term operands explicitly."""
        return self.atom_of(term1, term2)

    def atom(self, vid):
        """Return the original term pair associated with atom ``vid``."""
        if vid not in self._id_to_terms:
            raise KeyError(vid)
        return self._id_to_terms[vid]

    def atoms(self, vid):
        """Return the original term pair for ``vid`` through the public lookup API."""
        return self.atom(vid)

    def __contains__(self, vid):
        return vid in self._id_to_atom or vid in self._id_to_terms

    def __len__(self):
        return len(self._atom_to_id)

    def __iter__(self):
        return iter(self._id_to_atom)


atomMap = AtomMap

