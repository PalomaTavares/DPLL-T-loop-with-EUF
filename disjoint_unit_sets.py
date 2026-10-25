class DisjointUnionSets:
    def __init__(self, n):
        self.rank = [0] * n
        self.parent = list(range(n))
        self.trail = []
        self.explanation = {}

    def add(self):
        nid = len(self.parent)
        self.parent.append(nid)
        self.rank.append(0)
        return nid

    def find(self, i):
        
        root = self.parent[i]
      
        # Path Compression
        if self.parent[root] != root:
            self.parent[i] = self.find(root)
            return self.parent[i]
      
        return root
    def unionSets(self, x, y, reason=frozenset()):
        x_root = self.find(x)
        y_root = self.find(y)

        if x_root == y_root:
            return False

        # Union by Rank   
        if self.rank[x_root] < self.rank[y_root]:
            x_root, y_root = y_root, x_root

        self.trail.append(("parent", y_root, self.parent[y_root]))

        old_expl = self.explanation.get(x_root, frozenset())
        self.trail.append(("expl", x_root, old_expl))

        self.parent[y_root] = x_root
        if self.rank[x_root] == self.rank[y_root]:
            self.trail.append(("rank", x_root, self.rank[x_root]))
            self.rank[x_root] += 1

        self.explanation[x_root] = old_expl | self.explanation.get(y_root, frozenset()) | reason
        self.trail.append(("expl_removed", y_root, self.explanation.pop(y_root, None)))
        return True

    def mark(self):
        return len(self.trail)

    def undo(self, mark):
        while len(self.trail) > mark:
            kind, node, old = self.trail.pop()
            if kind == "parent":
                self.parent[node] = old
            elif kind == "rank":
                self.rank[node] = old
            elif kind == "expl":
                self.explanation[node] = old
            elif kind == "expl_removed":
                if old is not None:
                    self.explanation[node] = old
                else:
                    self.explanation.pop(node, None)