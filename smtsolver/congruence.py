class DisjointUnionSets:
    """Maintain equivalence classes with parent pointers and union ranks.

    ``parent`` identifies each node's current representative, while ``rank``
    is used to keep union operations shallow. Path compression makes repeated
    class lookups efficient.
    """

    def __init__(self, n):
        """Create ``n`` initially independent singleton classes."""
        self.rank = [0] * n
        self.parent = list(range(n))

    def add(self):
        """Append a new singleton element and return its node identifier."""
        nid = len(self.parent)
        self.parent.append(nid)
        self.rank.append(0)
        return nid

    def find(self, i):
        """Return the representative of ``i`` and compress its parent path."""

        root = self.parent[i]

        # Path Compression
        if self.parent[root] != root:
            self.parent[i] = self.find(root)
            return self.parent[i]
        return root

    def unionSets(self, x, y):
        """Merge the classes containing ``x`` and ``y``.

        Return ``False`` if the elements already share a class; otherwise,
        merge their roots and return ``True``.
        """
        x_root = self.find(x)
        y_root = self.find(y)
        if x_root == y_root:
            return False
        if self.rank[x_root] < self.rank[y_root]:
            x_root, y_root = y_root, x_root
        self.parent[y_root] = x_root
        if self.rank[x_root] == self.rank[y_root]:
            self.rank[x_root] += 1
        return True