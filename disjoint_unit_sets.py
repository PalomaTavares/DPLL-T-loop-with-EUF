class DisjointUnionSets:
    def __init__(self, n):
        self.rank = [0] * n
        self.parent = list(range(n))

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
    
    def unionSets(self, x, y):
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