"""Directed graph for course prerequisites and skill dependencies.

Used to build the personalized learning roadmap: an edge A -> B means
"A is a prerequisite of B". A topological sort gives a valid learning order.
"""
from collections import defaultdict, deque


class Graph:
    def __init__(self):
        self.adj = defaultdict(set)   # node -> set of nodes it points to
        self.nodes = set()

    def add_node(self, node):
        self.nodes.add(node)

    def add_edge(self, prerequisite, dependent):
        """prerequisite must be completed before dependent."""
        self.add_node(prerequisite)
        self.add_node(dependent)
        self.adj[prerequisite].add(dependent)

    def prerequisites_of(self, node) -> set:
        return {n for n in self.nodes if node in self.adj[n]}

    def topological_order(self) -> list:
        """Kahn's algorithm. Raises ValueError on a cycle."""
        in_degree = {n: 0 for n in self.nodes}
        for n in self.nodes:
            for m in self.adj[n]:
                in_degree[m] += 1

        queue = deque([n for n in self.nodes if in_degree[n] == 0])
        order = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for m in self.adj[node]:
                in_degree[m] -= 1
                if in_degree[m] == 0:
                    queue.append(m)

        if len(order) != len(self.nodes):
            raise ValueError("Graph has a cycle; cannot produce a roadmap order")
        return order

    def roadmap_for_goal(self, required_skills: list) -> list:
        """Restrict the topological order to just the skills needed for a goal."""
        full_order = self.topological_order()
        required_set = set(required_skills)
        return [n for n in full_order if n in required_set]
