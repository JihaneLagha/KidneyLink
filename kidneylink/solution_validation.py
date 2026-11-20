
from typing import Iterable, Hashable, Set

import networkx as nx


def validate_solution(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    structures: Iterable,
    target: int,
    max_cycle_length: int,
    max_path_length: int,
) -> bool:
    """
    Independently validate a kidney exchange solution.

    Returns True only if all selected structures are valid,
    vertex-disjoint, and cover at least target patients.
    """

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if target <= 0:
        raise ValueError("Target must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

    donors = set(altruistic_donors)

    for donor in donors:

        if donor not in graph:
            raise ValueError(f"Unknown altruistic donor: {donor}")

        if graph.nodes[donor].get("node_type") != "altruistic":
            raise ValueError(f"Invalid altruistic donor: {donor}")

        if graph.in_degree(donor) > 0:
            raise ValueError(
                f"Altruistic donor {donor} has incoming edges."
            )

    used_vertices = set()
    total_patients = 0

    for structure in structures:

        structure_type = getattr(
            structure, "structure_type", None
        )

        vertices = getattr(
            structure, "vertices", None
        )

        if vertices is None:
            return False

        vertices = tuple(vertices)

        if structure_type not in {"cycle", "path"}:
            return False

        if len(vertices) != len(set(vertices)):
            return False

        if not vertices:
            return False

        if not set(vertices).issubset(graph.nodes):
            return False

        # No vertex can participate in two exchanges.
        if used_vertices.intersection(vertices):
            return False

        # Validate exchange cycles.
        if structure_type == "cycle":

            cycle_length = len(vertices)

            if cycle_length < 2:
                return False

            if cycle_length > max_cycle_length:
                return False

            if not all(
                graph.nodes[v].get("node_type") == "pair"
                for v in vertices
            ):
                return False

            for index in range(cycle_length):

                current = vertices[index]
                nxt = vertices[(index + 1) % cycle_length]

                if not graph.has_edge(current, nxt):
                    return False

            total_patients += cycle_length

        # Validate altruistic donor paths.
        elif structure_type == "path":

            if len(vertices) < 2:
                return False

            path_length = len(vertices) - 1

            if path_length > max_path_length:
                return False

            starting_donor = vertices[0]

            if starting_donor not in donors:
                return False

            if graph.nodes[starting_donor].get(
                "node_type"
            ) != "altruistic":
                return False

            for vertex in vertices[1:]:

                if graph.nodes[vertex].get(
                    "node_type"
                ) != "pair":
                    return False

            for current, nxt in zip(
                vertices,
                vertices[1:],
            ):

                if not graph.has_edge(current, nxt):
                    return False

            # The altruistic donor is not counted.
            total_patients += len(vertices) - 1

        used_vertices.update(vertices)

    return total_patients >= target
