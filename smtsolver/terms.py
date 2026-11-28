from .congruence import DisjointUnionSets
from collections import defaultdict, deque
_PUSH_MARK = object()


class TermNode:
    __slots__ = ("symbol", "children", "id")

    def __init__(self, symbol, children, node_id):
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
        self.signature = defaultdict(set)
        self.use_list = defaultdict(set)
        self.pending = deque()

        self._trail = []

    def _new_id(self):
        nid = len(self.nodes)
        self.nodes.append(None)
        self.dsu.rank.append(0)
        self.dsu.parent.append(nid)
        return nid

    def _canon_id(self, node_id):
        return self.dsu.find(node_id)

    def _canonical(self, node):
        return self.nodes[self._canon_id(node.id)]

    def _merge(self, target_root, source_root):
        target_root = self.dsu.find(target_root)
        source_root = self.dsu.find(source_root)
        if target_root == source_root:
            return target_root

        self.dsu.unionSets(target_root, source_root)
        new_root = self.dsu.find(target_root)

        loser = source_root if new_root == target_root else target_root
        if loser in self.use_list:
            self.use_list.setdefault(new_root, set()).update(self.use_list.pop(loser))

        return new_root
    
    def resolve(self, term):
        symbol, raw_children = term

        child_nodes = [self.resolve(c) for c in raw_children]
        child_ids = tuple(self._canon_id(c.id) for c in child_nodes)

        key = (symbol, *child_ids)
        existing = self.table.get(key)
        if existing is not None:
            return self.nodes[self._canon_id(existing.id)]

        nid = self._new_id()
        node = TermNode(symbol, child_nodes, nid)
        self.nodes[nid] = node
        self.table[key] = node
        self.signature[(symbol, len(child_nodes))].add(nid)

        for child in child_nodes:
            self.use_list[self._canon_id(child.id)].add(nid)

        return node

    def _are_congruent(self, u, v):
        if u.symbol != v.symbol or len(u.children) != len(v.children):
            return False
        for u_child, v_child in zip(u.children, v.children):
            if self.dsu.find(u_child.id) != self.dsu.find(v_child.id):
                return False
        return True

    def union(self, u_id, v_id):
        canon_u = self.dsu.find(u_id)
        canon_v = self.dsu.find(v_id)
        if canon_u == canon_v:
            return False

        self.pending.append((u_id, v_id))
        self._merge(canon_u, canon_v)
        return True

    
    def propagate_congruence(self):
        while self.pending:
            u_id, v_id = self.pending.popleft()
            u = self.nodes[u_id]
            v = self.nodes[v_id]

            canon_u = self.dsu.find(u_id)
            canon_v = self.dsu.find(v_id)
            parents = self.use_list.get(canon_u, set()) | self.use_list.get(canon_v, set())

            for p_id in list(parents):
                p = self.nodes[p_id]
                cp = self.dsu.find(p_id)
                sig = (p.symbol, len(p.children))

                for q_id in list(self.signature.get(sig, set())):
                    cq = self.dsu.find(q_id)
                    if cq == cp:
                        continue
                    q = self.nodes[q_id]
                    if self._are_congruent(p, q):
                        self.pending.append((p_id, q_id))
                        self._merge(cp, cq)
                        cp = self.dsu.find(cp)

        self._rebuild_table()

    def check_disequalities(self, disequalities):
        for t1, t2 in disequalities:
            n1 = self.resolve(t1)
            n2 = self.resolve(t2)
            if self.dsu.find(n1.id) == self.dsu.find(n2.id):
                return False
        return True

    def _rebuild_table(self):
            new_table = {}
            for key, node in self.table.items():
                symbol, *child_ids = key
                canon_children = tuple(self.dsu.find(cid) for cid in child_ids)
                new_key = (symbol, *canon_children)
                cid = self.dsu.find(node.id)
                new_table[new_key] = self.nodes[cid]
            self.table = new_table


class DatatypeTermBuilder(TermBuilder):
    def __init__(self, constructors):
        super().__init__()
        self.constructors = set(constructors)

    def check(self):
        if self.has_constructor_clash():
            return False, "clash"
        if self.has_cycle():
            return False, "cycle"
        self.propagate_congruence()
        if self.has_constructor_clash():
            return False, "clash"
        if self.has_cycle():
            return False, "cycle"
        return True, None

    def propagate_congruence(self):
        while True:
            super().propagate_congruence()
            if not self._apply_injectivity():
                break
        super().propagate_congruence()

    def _apply_injectivity(self):
        changed = False
        for (symbol, _), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue
            groups = {}
            for nid in node_ids:
                root = self.dsu.find(nid)
                groups.setdefault(root, []).append(nid)
            for members in groups.values():
                if len(members) < 2:
                    continue
                ref_children = self.nodes[members[0]].children
                for other in members[1:]:
                    other_children = self.nodes[other].children
                    for c_ref, c_other in zip(ref_children, other_children):
                        if self.union(c_ref.id, c_other.id):
                            changed = True
        return changed

    def has_constructor_clash(self):
        classes_by_root = {}
        for (symbol, _), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue
            for nid in node_ids:
                root = self.dsu.find(nid)
                classes_by_root.setdefault(root, set()).add(symbol)
        return any(len(symbols) > 1 for symbols in classes_by_root.values())

    def has_cycle(self):
        graph = {}
        for (symbol, _), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue
            for nid in node_ids:
                root = self.dsu.find(nid)
                targets = graph.setdefault(root, set())
                for child in self.nodes[nid].children or ():
                    targets.add(self.dsu.find(child.id))

        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in graph}

        def dfs(node):
            color[node] = GRAY
            for neighbor in graph.get(node, ()):
                if color.get(neighbor, WHITE) == GRAY:
                    return True
                if color.get(neighbor, WHITE) == WHITE and dfs(neighbor):
                    return True
            color[node] = BLACK
            return False

        return any(color[node] == WHITE and dfs(node) for node in graph)

