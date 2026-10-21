from disjoint_unit_sets import DisjointUnionSets

class TermNode:
    __slots__ = ("symbol", "children", "id") #f(g(b))   ("f", [(("g", [("b", [])])
    def __init__ (self, symbol, children,node_id):
        self.symbol = symbol
        self.children = children
        self.id = node_id 
    def __repr__(self):
        if not self.children:
            return self.symbol
        return f"{self.symbol}({', '.join(map(repr, self.children))})"

class TermBuilder:
    def __init__(self):
        self.table = {}
        self.nodes = []
        self.dsu = DisjointUnionSets(0)

    def new_id(self):
        nid = len(self.nodes)
        self.nodes.append(None)

        #expandDUS
        self.dsu.rank.append(0)
        self.dsu.parent.append(nid)
        return nid
    def canon_id(self, node_id):
        return self.dsu.find(node_id)
    def canonical(self, node):
        return self.nodes[self.canon_id(node.id)]

    def resolve(self, term):
        symbol, raw_children = term

        # leafs first
        child_nodes = [self.resolve(c) for c in raw_children]
        # canon id
        child_ids = tuple(self.canon_id(c.id) for c in child_nodes)

        # cdeduplication
        key = (symbol, *child_ids)

        # already existes? canon
        existing = self.table.get(key)
        if existing is not None:
            return self.nodes[self.canon_id(existing.id)]

        # new node
        nid = self.new_id()
        node = TermNode(symbol, child_nodes, nid)
        self.nodes[nid] = node
        self.table[key] = node
        return node

