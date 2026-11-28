
import random
from typing import Hashable, Optional, Tuple

import networkx as nx

from kidneylink.k_path import find_directed_k_path


Cycle = Tuple[Hashable, ...]


def _is_valid_cycle(
    graph: nx.DiGraph,
    cycle: Cycle,
    minimum_length: int,
    maximum_length: Optional[int] = None,
) -> bool:
    """Independently verify a simple directed cycle."""

    if len(cycle) < minimum_length:
        return False

    if maximum_length is not None and len(cycle) > maximum_length:
        return False

    if len(set(cycle)) != len(cycle):
        return False

    if any(vertex not in graph for vertex in cycle):
        return False

    return all(
        graph.has_edge(
            cycle[i],
            cycle[(i + 1) % len(cycle)],
        )
        for i in range(len(cycle))
    )


def _poly_partition_check(
    graph: nx.DiGraph,
    k: int,
    left: set,
    right: set,
    max_cycle_length: Optional[int] = None,
) -> Optional[Cycle]:
    """
    Zehavi's polynomial partition check.

    Finds a shortest k-vertex path inside L and a shortest
    return path avoiding its internal vertices.

    The shortest return path is used to enforce the optional
    maximum cycle length.
    """

    left_graph = graph.subgraph(left)

    for start in left:

        for end in left:

            if start == end:
                continue

            try:
                path = nx.shortest_path(
                    left_graph,
                    source=start,
                    target=end,
                )
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue

            if len(path) != k:
                continue

            internal_vertices = set(path[1:-1])

            remaining_vertices = (
                set(graph.nodes) - internal_vertices
            )

            remaining_graph = graph.subgraph(
                remaining_vertices
            )

            try:
                return_path = nx.shortest_path(
                    remaining_graph,
                    source=end,
                    target=start,
                )
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue

            cycle = tuple(path + return_path[1:-1])

            if _is_valid_cycle(
                graph,
                cycle,
                k,
                max_cycle_length,
            ):
                return cycle

    return None


def reconstruct_long_directed_cycle(
    graph: nx.DiGraph,
    k: int,
    path_repetitions: int = 100,
    partition_repetitions: Optional[int] = None,
    seed: int = 42,
    max_cycle_length: Optional[int] = None,
) -> Optional[Cycle]:
    """
    Randomized Zehavi-style Long Directed Cycle algorithm.

    Returns a reconstructed simple directed cycle containing
    at least k vertices and, if specified, at most
    max_cycle_length vertices.

    Phase 1:
        Searches for cycles of lengths k through 2k.

    Phase 2:
        Searches for longer cycles using randomized
        vertex partitions and polynomial-time shortest paths.

    A negative result after finite repetitions is probabilistic.
    """

    # -------------------------------------------------
    # 1. Validate inputs
    # -------------------------------------------------

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if (
        not isinstance(k, int)
        or isinstance(k, bool)
        or k < 2
    ):
        raise ValueError("k must be an integer of at least 2.")

    if (
        not isinstance(path_repetitions, int)
        or isinstance(path_repetitions, bool)
        or path_repetitions <= 0
    ):
        raise ValueError("path_repetitions must be positive.")

    if partition_repetitions is not None:
        if (
            not isinstance(partition_repetitions, int)
            or isinstance(partition_repetitions, bool)
            or partition_repetitions <= 0
        ):
            raise ValueError(
                "partition_repetitions must be positive."
            )

    if max_cycle_length is not None:
        if (
            not isinstance(max_cycle_length, int)
            or isinstance(max_cycle_length, bool)
            or max_cycle_length < k
        ):
            raise ValueError(
                "max_cycle_length must be an integer "
                "greater than or equal to k."
            )

    if graph.number_of_nodes() < k:
        return None

    # -------------------------------------------------
    # 2. Phase 1: cycles between k and 2k
    # -------------------------------------------------

    attempt_seed = seed
    edges = list(graph.edges)

    upper_length = min(
        2 * k,
        graph.number_of_nodes(),
    )

    if max_cycle_length is not None:
        upper_length = min(
            upper_length,
            max_cycle_length,
        )

    for length in range(k, upper_length + 1):

        for u, v in edges:

            # Edge u -> v closes path v -> ... -> u.
            path = find_directed_k_path(
                graph=graph,
                start=v,
                end=u,
                k=length,
                repetitions=path_repetitions,
                seed=attempt_seed,
            )

            attempt_seed += 1

            if path is None:
                continue

            cycle = tuple(path)

            if _is_valid_cycle(
                graph,
                cycle,
                k,
                max_cycle_length,
            ):
                return cycle

    # -------------------------------------------------
    # 3. Phase 2: cycles longer than 2k
    # -------------------------------------------------

    # If the maximum length is at most 2k, Phase 1
    # has already covered the complete permitted range.
    if (
        max_cycle_length is not None
        and max_cycle_length <= 2 * k
    ):
        return None

    if partition_repetitions is None:
        partition_repetitions = 10 * (4 ** k)

    rng = random.Random(seed)

    for _ in range(partition_repetitions):

        left = set()
        right = set()

        for vertex in graph.nodes:

            if rng.random() < 0.5:
                left.add(vertex)
            else:
                right.add(vertex)

        cycle = _poly_partition_check(
            graph=graph,
            k=k,
            left=left,
            right=right,
            max_cycle_length=max_cycle_length,
        )

        if cycle is not None:
            return cycle

    return None


def has_long_directed_cycle(
    graph: nx.DiGraph,
    k: int,
    path_repetitions: int = 100,
    partition_repetitions: Optional[int] = None,
    seed: int = 42,
    max_cycle_length: Optional[int] = None,
) -> bool:
    """Boolean interface for long directed cycle detection."""

    return reconstruct_long_directed_cycle(
        graph=graph,
        k=k,
        path_repetitions=path_repetitions,
        partition_repetitions=partition_repetitions,
        seed=seed,
        max_cycle_length=max_cycle_length,
    ) is not None


def find_long_directed_cycle(
    graph: nx.DiGraph,
    k: int,
    path_repetitions: int = 100,
    partition_repetitions: Optional[int] = None,
    seed: int = 42,
    max_cycle_length: Optional[int] = None,
) -> bool:
    """Backward-compatible Boolean interface."""

    return has_long_directed_cycle(
        graph=graph,
        k=k,
        path_repetitions=path_repetitions,
        partition_repetitions=partition_repetitions,
        seed=seed,
        max_cycle_length=max_cycle_length,
    )
