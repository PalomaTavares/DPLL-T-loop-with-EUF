from disjoint_unit_sets import DisjointUnionSets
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

    def push(self):
        self._trail.append(("builder", self.dsu.mark()))

    def pop(self):
        kind, dsu_mark = self._trail.pop()
        assert kind is _PUSH_MARK, "pop() sem push() correspondente"
        while self._trail and self._trail[-1][0] is not _PUSH_MARK:
            op, *args = self._trail.pop()
            if op == "node":
                nid = args[0]
                self.nodes[nid] = None
                for k in [k for k, v in self.table.items() if v.id == nid]:
                    del self.table[k]
                for s in self.signature.values():
                    s.discard(nid)
                for s in self.use_list.values():
                    s.discard(nid)
            elif op == "table":
                key, old = args
                if old is None:
                    self.table.pop(key, None)
                else:
                    self.table[key] = old
            elif op == "sig":
                sig, nid = args
                self.signature[sig].discard(nid)
            elif op == "use":
                ch, nid = args
                self.use_list[ch].discard(nid)
        self.dsu.undo(dsu_mark)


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

        self.use_list[target_root].update(self.use_list.get(source_root, set()))
        self.use_list.pop(source_root, None)
        self.dsu.unionSets(target_root, source_root)
        return self.dsu.find(target_root)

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

    def _congruence_reason(self, p, q):
        reason = frozenset()
        for cp_child, cq_child in zip(p.children, q.children):
            reason |= self.explain(cp_child.id, cq_child.id)
        return reason

    def explain(self, u_id, v_id):
        canon_u = self.dsu.find(u_id)
        canon_v = self.dsu.find(v_id)
        if canon_u == canon_v:
            return self.dsu.explanation.get(canon_u, frozenset())
        return frozenset()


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
    
