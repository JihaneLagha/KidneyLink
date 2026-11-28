import random
from typing import Hashable, Optional, Set, Tuple

import networkx as nx


Path = Tuple[Hashable, ...]


def _validate_path(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    path: Path,
    target: int,
) -> bool:
    """Independently validate a reconstructed altruistic path."""

    if len(path) != target + 1:
        return False

    if len(set(path)) != len(path):
        return False

    donor = path[0]

    if donor not in altruistic_donors:
        return False

    if graph.nodes[donor].get("node_type") != "altruistic":
        return False

    if graph.in_degree(donor) != 0:
        return False

    for vertex in path[1:]:
        if graph.nodes[vertex].get("node_type") != "pair":
            return False

    return all(
        graph.has_edge(path[i], path[i + 1])
        for i in range(len(path) - 1)
    )


def reconstruct_altruistic_path_fpt(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    target: int,
    repetitions: int = 100,
    seed: int = 42,
) -> Optional[Path]:
    """
    Randomized color-coding algorithm for an altruistic path
    covering exactly target patient-donor pairs.

    Uses target + 1 colors and subset dynamic programming.

    The altruistic donor is included as the first vertex
    but is not counted as a patient.

    Returns:
        A tuple containing the donor followed by exactly
        target patient-pair vertices, or None if no witness
        is found within the repetition budget.

    Per coloring, with k = target + 1:
        Time:  O(2^k * m)
        Space: O(2^k * n)

    Here n is the number of vertices and m is the number
    of directed edges.

    A negative result after finite repetitions is probabilistic,
    not an absolute proof of non-existence.
    """

    # -----------------------------------------------------
    # 1. Validate inputs
    # -----------------------------------------------------

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if not isinstance(target, int) or isinstance(target, bool):
        raise ValueError("Target must be a positive integer.")

    if target <= 0:
        raise ValueError("Target must be positive.")

    if (
        not isinstance(repetitions, int)
        or isinstance(repetitions, bool)
        or repetitions <= 0
    ):
        raise ValueError("Repetitions must be positive.")

    if not altruistic_donors.issubset(graph.nodes):
        raise ValueError("Unknown altruistic donor.")

    donors = set(altruistic_donors)

    # Validate altruistic donor vertices.
    for donor in donors:

        if graph.nodes[donor].get("node_type") != "altruistic":
            raise ValueError(
                f"Invalid altruistic donor vertex: {donor}"
            )

        if graph.in_degree(donor) != 0:
            raise ValueError(
                f"Altruistic donor {donor} cannot have incoming edges."
            )

    # Only patient-pair vertices may follow a donor.
    pair_vertices = {
        vertex
        for vertex, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    }

    if len(pair_vertices) < target or not donors:
        return None

    # -----------------------------------------------------
    # 2. Initialize reproducible random coloring
    # -----------------------------------------------------

    k = target + 1
    rng = random.Random(seed)
    vertices = list(graph.nodes)

    # -----------------------------------------------------
    # 3. Independent randomized repetitions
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
        # None identifies an initial altruistic donor.

        predecessors = {}
        current_states = set()

        for donor in donors:

            mask = 1 << coloring[donor]
            state = (mask, donor)

            if state not in predecessors:
                predecessors[state] = None
                current_states.add(state)

        # -------------------------------------------------
        # 4. Subset dynamic programming
        # -------------------------------------------------

        for _patient_count in range(target):

            next_states = set()

            for mask, last in current_states:

                for nxt in graph.successors(last):

                    # Only patient-pair vertices are allowed.
                    if nxt not in pair_vertices:
                        continue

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
        # 5. Find a state using all target + 1 colors
        # -------------------------------------------------

        full_mask = (1 << k) - 1

        final_state = next(
            (
                state
                for state in current_states
                if state[0] == full_mask
            ),
            None,
        )

        if final_state is None:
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
        reconstructed_path = tuple(path)

        # -------------------------------------------------
        # 7. Independently validate the witness
        # -------------------------------------------------

        if not _validate_path(
            graph,
            donors,
            reconstructed_path,
            target,
        ):
            raise RuntimeError(
                "The FPT algorithm reconstructed an invalid "
                "altruistic path."
            )

        return reconstructed_path

    # No colorful witness found within the repetition budget.
    return None


def find_altruistic_path_fpt(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    target: int,
    repetitions: int = 100,
    seed: int = 42,
) -> bool:
    """
    Boolean compatibility wrapper.

    Returns True if a valid altruistic path covering
    exactly target patients is found.
    """

    return reconstruct_altruistic_path_fpt(
        graph=graph,
        altruistic_donors=altruistic_donors,
        target=target,
        repetitions=repetitions,
        seed=seed,
    ) is not None
