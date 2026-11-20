
from functools import lru_cache
from typing import Dict, Hashable, Set, List, Optional

import networkx as nx

from kidneylink.colorful_structures import (
    f,
    find_colorful_cycle,
    find_colorful_altruistic_path,
)

from kidneylink.exact_solver import ExchangeStructure


def _validate_altruistic_donors(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
) -> None:
    """Validate altruistic donor vertices."""

    for donor in altruistic_donors:

        if donor not in graph:
            raise ValueError(
                f"Unknown altruistic donor: {donor}"
            )

        if graph.nodes[donor].get("node_type") != "altruistic":
            raise ValueError(
                f"Invalid altruistic donor: {donor}"
            )

        if graph.in_degree(donor) > 0:
            raise ValueError(
                f"Altruistic donor {donor} cannot have incoming edges."
            )


def _validate_coloring(
    graph: nx.DiGraph,
    coloring: Dict[Hashable, int],
    target: int,
) -> None:
    """Validate the vertex coloring."""

    number_of_colors = 3 * target

    if set(coloring) != set(graph.nodes):
        raise ValueError(
            "Every graph vertex must have a color."
        )

    if any(
        not isinstance(color, int)
        or color < 0
        or color >= number_of_colors
        for color in coloring.values()
    ):
        raise ValueError(
            "Color outside the permitted range."
        )


def _has_altruistic_path_of_length(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    length: int,
) -> bool:
    """Check for a simple altruistic path of exactly length edges."""

    pair_vertices = {
        v for v, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    }

    def search(current, visited, depth):

        if depth == length:
            return True

        for nxt in graph.successors(current):

            if nxt not in pair_vertices or nxt in visited:
                continue

            if search(nxt, visited | {nxt}, depth + 1):
                return True

        return False

    for donor in altruistic_donors:

        if search(donor, {donor}, 0):
            return True

    return False


def _find_altruistic_path_of_length(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    length: int,
) -> Optional[tuple]:
    """Return a simple altruistic path of exactly length edges."""

    pair_vertices = {
        v for v, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    }

    def search(current, path, depth):

        if depth == length:
            return tuple(path)

        for nxt in graph.successors(current):

            if nxt not in pair_vertices or nxt in path:
                continue

            result = search(
                nxt,
                path + [nxt],
                depth + 1,
            )

            if result is not None:
                return result

        return None

    for donor in altruistic_donors:

        result = search(
            donor,
            [donor],
            0,
        )

        if result is not None:
            return result

    return None


def _has_cycle_in_length_range(
    graph: nx.DiGraph,
    minimum_length: int,
    maximum_length: int,
) -> bool:
    """Find a simple directed cycle within the specified edge range."""

    pairs = {
        v for v, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    }

    def search(start, current, visited, depth):

        if graph.has_edge(current, start):
            cycle_length = depth + 1

            if (
                cycle_length >= 2
                and minimum_length <= cycle_length <= maximum_length
            ):
                return True

        if depth >= maximum_length:
            return False

        for nxt in graph.successors(current):

            if nxt not in pairs or nxt in visited:
                continue

            if search(
                start,
                nxt,
                visited | {nxt},
                depth + 1,
            ):
                return True

        return False

    for start in pairs:

        if search(start, start, {start}, 0):
            return True

    return False


def _find_cycle_in_length_range(
    graph: nx.DiGraph,
    minimum_length: int,
    maximum_length: int,
) -> Optional[tuple]:
    """Return a simple directed cycle within the specified edge range."""

    pairs = {
        v for v, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    }

    for start in pairs:

        def search(current, path):

            depth = len(path) - 1

            if graph.has_edge(current, start):

                cycle_length = depth + 1

                if (
                    cycle_length >= 2
                    and minimum_length <= cycle_length <= maximum_length
                ):
                    return tuple(path)

            if depth >= maximum_length:
                return None

            for nxt in graph.successors(current):

                if nxt not in pairs or nxt in path:
                    continue

                result = search(
                    nxt,
                    path + [nxt],
                )

                if result is not None:
                    return result

            return None

        result = search(start, [start])

        if result is not None:
            return result

    return None


def solve_coloring_instance(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    coloring: Dict[Hashable, int],
    target: int,
    max_cycle_length: int,
    max_path_length: int,
) -> bool:
    """Solve one fixed-coloring instance."""

    if target <= 0:
        raise ValueError("Target must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

    _validate_altruistic_donors(
        graph,
        altruistic_donors,
    )

    number_of_colors = 3 * target
    full_mask = (1 << number_of_colors) - 1

    _validate_coloring(
        graph,
        coloring,
        target,
    )

    # Special case 1: long altruistic path.
    if max_path_length >= target:

        if _has_altruistic_path_of_length(
            graph,
            altruistic_donors,
            target,
        ):
            return True

    # Special case 2: long exchange cycle.
    if max_cycle_length >= target:

        if _has_cycle_in_length_range(
            graph,
            target,
            max_cycle_length,
        ):
            return True

    # Apply reduced limits only after special cases.
    reduced_path_length = min(max_path_length, target - 1)
    reduced_cycle_length = min(max_cycle_length, target - 1)

    def mask_to_colors(mask):
        return {
            c for c in range(number_of_colors)
            if mask & (1 << c)
        }

    @lru_cache(maxsize=None)
    def f_cached(color_mask, patients):
        return f(
            graph=graph,
            altruistic_donors=altruistic_donors,
            coloring=coloring,
            required_colors=mask_to_colors(color_mask),
            patient_count=patients,
            max_cycle_length=reduced_cycle_length,
            max_path_length=reduced_path_length,
        )

    @lru_cache(maxsize=None)
    def D(color_mask, patients):

        if patients == 0:
            return True

        if color_mask == 0 or patients < 0:
            return False

        submask = color_mask

        while submask:

            for i in range(1, patients + 1):

                if f_cached(submask, i):

                    remaining = color_mask ^ submask

                    if D(remaining, patients - i):
                        return True

            submask = (submask - 1) & color_mask

        return False

    # A feasible solution covers between target and 2*target patients.
    for patients in range(target, 2 * target + 1):

        if D(full_mask, patients):
            return True

    return False


def solve_coloring_instance_with_witness(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    coloring: Dict[Hashable, int],
    target: int,
    max_cycle_length: int,
    max_path_length: int,
) -> Optional[List[ExchangeStructure]]:
    """
    Solve one fixed-coloring instance and reconstruct
    the actual vertex-disjoint exchange structures.

    Returns:
        A list of ExchangeStructure objects if a feasible
        solution covering at least target patients is found.

        None if no feasible solution is found for this coloring.
    """

    # -----------------------------------------------------
    # 1. Validate input
    # -----------------------------------------------------

    if target <= 0:
        raise ValueError("Target must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

    _validate_altruistic_donors(
        graph,
        altruistic_donors,
    )

    number_of_colors = 3 * target
    full_mask = (1 << number_of_colors) - 1

    _validate_coloring(
        graph,
        coloring,
        target,
    )

    # -----------------------------------------------------
    # 2. Handle long altruistic paths
    # -----------------------------------------------------

    if max_path_length >= target:

        path = _find_altruistic_path_of_length(
            graph,
            altruistic_donors,
            target,
        )

        if path is not None:

            return [
                ExchangeStructure(
                    "path",
                    path,
                )
            ]

    # -----------------------------------------------------
    # 3. Handle long exchange cycles
    # -----------------------------------------------------

    if max_cycle_length >= target:

        cycle = _find_cycle_in_length_range(
            graph,
            max(2, target),
            max_cycle_length,
        )

        if cycle is not None:

            return [
                ExchangeStructure(
                    "cycle",
                    cycle,
                )
            ]

    # -----------------------------------------------------
    # 4. Apply reduced limits
    # -----------------------------------------------------

    reduced_path_length = min(
        max_path_length,
        target - 1,
    )

    reduced_cycle_length = min(
        max_cycle_length,
        target - 1,
    )

    def mask_to_colors(mask):

        return {
            color
            for color in range(number_of_colors)
            if mask & (1 << color)
        }

    # -----------------------------------------------------
    # 5. Find an actual colorful exchange structure
    # -----------------------------------------------------

    @lru_cache(maxsize=None)
    def find_structure(color_mask, patients):

        required_colors = mask_to_colors(color_mask)

        # Try an exchange cycle.
        if len(required_colors) == patients:

            cycle = find_colorful_cycle(
                graph=graph,
                coloring=coloring,
                required_colors=required_colors,
                max_cycle_length=reduced_cycle_length,
            )

            if cycle is not None:

                return ExchangeStructure(
                    "cycle",
                    cycle,
                )

        # Try an altruistic donor path.
        if len(required_colors) == patients + 1:

            path = find_colorful_altruistic_path(
                graph=graph,
                altruistic_donors=altruistic_donors,
                coloring=coloring,
                required_colors=required_colors,
                patient_count=patients,
                max_path_length=reduced_path_length,
            )

            if path is not None:

                return ExchangeStructure(
                    "path",
                    path,
                )

        return None

    # -----------------------------------------------------
    # 6. Dynamic programming with reconstruction
    # -----------------------------------------------------

    choices = {}

    @lru_cache(maxsize=None)
    def D(color_mask, patients):

        if patients == 0:
            return True

        if color_mask == 0 or patients < 0:
            return False

        submask = color_mask

        while submask:

            remaining = color_mask ^ submask

            for i in range(1, patients + 1):

                structure = find_structure(
                    submask,
                    i,
                )

                if structure is None:
                    continue

                if D(
                    remaining,
                    patients - i,
                ):

                    choices[(color_mask, patients)] = (
                        submask,
                        i,
                        structure,
                    )

                    return True

            submask = (submask - 1) & color_mask

        return False

    # -----------------------------------------------------
    # 7. Find a solution covering at least target patients
    # -----------------------------------------------------

    for patients in range(
        target,
        2 * target + 1,
    ):

        if D(full_mask, patients):

            # ---------------------------------------------
            # 8. Reconstruct the complete solution
            # ---------------------------------------------

            structures = []

            current_mask = full_mask
            remaining_patients = patients

            while remaining_patients > 0:

                choice = choices.get(
                    (current_mask, remaining_patients)
                )

                if choice is None:
                    raise RuntimeError(
                        "DP reconstruction failed."
                    )

                submask, covered, structure = choice

                structures.append(structure)

                current_mask ^= submask
                remaining_patients -= covered

            return structures

    return None
