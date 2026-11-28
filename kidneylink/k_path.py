import random
from typing import Hashable, Optional, Tuple

import networkx as nx


def find_directed_k_path(
    graph: nx.DiGraph,
    start: Hashable,
    end: Hashable,
    k: int,
    repetitions: int = 100,
    seed: int = 42,
) -> Optional[Tuple[Hashable, ...]]:
    """
    Find a simple directed path containing exactly k vertices
    from start to end using randomized color-coding.

    Returns:
        A tuple of path vertices if a path is found.
        None if no path is found within the repetition budget.

    A negative result after finite repetitions is probabilistic,
    not a proof of non-existence.

    For each coloring, subset DP stores states (mask, last),
    where mask represents the colors used and last is the
    current endpoint.

    Predecessor states allow reconstruction without a second
    search.

    Per coloring:
        Time:  O(2^k * (n + m))
        Space: O(2^k * n)

    Here n is the number of vertices and m is the number
    of directed edges.
    """

    # -----------------------------------------------------
    # 1. Validate inputs
    # -----------------------------------------------------

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if k <= 0:
        raise ValueError("k must be positive.")

    if repetitions <= 0:
        raise ValueError("Repetitions must be positive.")

    if start not in graph or end not in graph:
        raise ValueError("Start and end must exist in the graph.")

    if k > graph.number_of_nodes():
        return None

    if k == 1:
        return (start,) if start == end else None

    if start == end:
        return None

    # -----------------------------------------------------
    # 2. Initialize reproducible random coloring
    # -----------------------------------------------------

    rng = random.Random(seed)
    vertices = list(graph.nodes)

    # -----------------------------------------------------
    # 3. Independent color-coding repetitions
    # -----------------------------------------------------

    for _ in range(repetitions):

        coloring = {
            vertex: rng.randrange(k)
            for vertex in vertices
        }

        # State: (color mask, last vertex)
        #
        # Value: predecessor state.
        #
        # None identifies the initial state.

        initial_mask = 1 << coloring[start]
        initial_state = (initial_mask, start)

        predecessors = {
            initial_state: None
        }

        current_states = {initial_state}

        # -------------------------------------------------
        # 4. Subset dynamic programming
        # -------------------------------------------------

        for _size in range(1, k):

            next_states = set()

            for mask, last in current_states:

                for nxt in graph.successors(last):

                    bit = 1 << coloring[nxt]

                    # A colorful path cannot repeat a color.
                    if mask & bit:
                        continue

                    new_mask = mask | bit
                    new_state = (new_mask, nxt)

                    if new_state in predecessors:
                        continue

                    predecessors[new_state] = (mask, last)
                    next_states.add(new_state)

            current_states = next_states

            if not current_states:
                break

        # -------------------------------------------------
        # 5. Find a path using all k colors
        # -------------------------------------------------

        full_mask = (1 << k) - 1
        final_state = (full_mask, end)

        if final_state not in predecessors:
            continue

        # -------------------------------------------------
        # 6. Reconstruct the actual path
        # -------------------------------------------------

        path = []
        state = final_state

        while state is not None:

            _, vertex = state
            path.append(vertex)

            state = predecessors[state]

        path.reverse()

        return tuple(path)

    # No colorful path was found within the repetition budget.
    return None


def has_directed_k_path(
    graph: nx.DiGraph,
    start: Hashable,
    end: Hashable,
    k: int,
    repetitions: int = 100,
    seed: int = 42,
) -> bool:
    """
    Boolean compatibility wrapper around find_directed_k_path.

    Returns True if a directed path containing exactly k
    vertices is found, otherwise False.
    """

    return find_directed_k_path(
        graph=graph,
        start=start,
        end=end,
        k=k,
        repetitions=repetitions,
        seed=seed,
    ) is not None
