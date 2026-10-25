from collections import defaultdict

from attr import frozen

class atomMap:
    def __init__(self):
        self._atom_to_id = {}
        self._id_to_atom = {}
        self._next_id = 1

    def term_key(term):
        symbol, children = term
        return (symbol, tuple(atomMap.term_key(c) for c in children))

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
        return vid
    def atom_of_terms(self, term1, term2):
        return self.atom_of(term1, term2)

    def atoms(self, vid):
        key1, key2 = self._id_to_atom[vid]
        return (self.unkey(key1), self.unkey(key2))

    @staticmethod
    def _unkey(key):
        symbol, children = key
        return (symbol, [atomMap._unkey(c) for c in children])

    def __contains__(self, vid):
        return vid in self._id_to_atom

    def __len__(self):
        return len(self._atom_to_id)

