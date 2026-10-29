from term import TermBuilder


class DatatypeTermBuilder(TermBuilder):
    def __init__(self, constructors):
        super().__init__()
        self.constructors = set(constructors)

    def propagate_congruence(self):
        if not self.constructors:
            return

        while self.pending:
            u_id, v_id = self.pending.popleft()
            u = self.nodes[u_id]
            v = self.nodes[v_id]

            if u.symbol not in self.constructors or v.symbol not in self.constructors:
                continue

            canon_u = self.dsu.find(u_id)
            canon_v = self.dsu.find(v_id)
            parents = self.use_list.get(canon_u, set()) | self.use_list.get(canon_v, set())

            for p_id in list(parents):
                p = self.nodes[p_id]
                if p.symbol not in self.constructors:
                    continue
                cp = self.dsu.find(p_id)
                sig = (p.symbol, len(p.children))

                for q_id in list(self.signature.get(sig, set())):
                    if q_id == p_id:
                        continue
                    cq = self.dsu.find(q_id)
                    if cq == cp:
                        continue
                    q = self.nodes[q_id]
                    if q.symbol not in self.constructors:
                        continue
                    if self._are_congruent(p, q):
                        self.pending.append((p_id, q_id))
                        self._merge(cp, cq)
                        cp = self.dsu.find(cp)

        self._rebuild_table()
        
    def _apply_injectivity(self):
        changed = False

        for (symbol, arity), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue

            groups = {}
            for nid in node_ids:
                root = self.dsu.find(nid)
                groups.setdefault(root, []).append(nid)

            for members in groups.values():
                if len(members) < 2:
                    continue

                ref = members[0]
                ref_children = self.nodes[ref].children

                for other in members[1:]:
                    other_children = self.nodes[other].children
                    for c_ref, c_other in zip(ref_children, other_children):
                        if self.union(c_ref, c_other):
                            changed = True

        return changed