from term import TermBuilder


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
        while(True):
            super().propagate_congruence()
            if not self._apply_injectivity():
                break
        super().propagate_congruence()
        
    def _apply_injectivity(self):
        #return False testing if test will fail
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

                ref = members[0]
                ref_children = self.nodes[ref].children

                for other in members[1:]:
                    other_children = self.nodes[other].children
                    for c_ref, c_other in zip(ref_children, other_children):
                        if self.union(c_ref.id, c_other.id):
                            changed = True

        return changed
    
    def has_constructor_clash(self): #disjuntion
        classes_by_root = {}
        for (symbol, _), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue
            for nid in node_ids:
                root = self.dsu.find(nid)
                classes_by_root.setdefault(root, set()).add(symbol)

        for symbols in classes_by_root.values():
            if len(symbols) > 1:
                return True

        return False
    
    def has_cycle(self):
        graph = {}
        for (symbol, _), node_ids in self.signature.items():
            if symbol not in self.constructors:
                continue
            for nid in node_ids:
                root = self.dsu.find(nid)
                children = self.nodes[nid].children or []
                targets = graph.setdefault(root, set())
                for child in children:
                    targets.add(self.dsu.find(child.id))

        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in graph}

        def dfs(node):
            color[node] = GRAY
            for neighbor in graph.get(node, ()):
                c = color.get(neighbor, WHITE)
                if c == GRAY: #!= WHITE: testing
                    return True
                if c == WHITE and dfs(neighbor):
                    return True
            color[node] = BLACK
            return False

        for node in graph:
            if color[node] == WHITE and dfs(node):
                return True

        return False

