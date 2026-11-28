class AtomMap:
    def __init__(self):
        self._atom_to_id = {}
        self._id_to_atom = {}
        self._id_to_terms = {}
        self._next_id = 1

    @staticmethod
    def term_key(term):
        symbol, children = term
        return (symbol, tuple(AtomMap.term_key(child) for child in children))

    def atom_of(self, term1, term2):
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
        return self.atom_of(term1, term2)

    def atom(self, vid):
        if vid not in self._id_to_terms:
            raise KeyError(vid)
        return self._id_to_terms[vid]

    def atoms(self, vid):
        return self.atom(vid)

    def __contains__(self, vid):
        return vid in self._id_to_atom or vid in self._id_to_terms

    def __len__(self):
        return len(self._atom_to_id)

    def __iter__(self):
        return iter(self._id_to_atom)


atomMap = AtomMap

