from dataclasses import dataclass
from time import perf_counter
from typing import Hashable, List, Optional, Set

import networkx as nx

from kidneylink.color_coding import assign_random_colors
from kidneylink.dynamic_programming import (
    solve_coloring_instance_with_witness,
)
from kidneylink.exact_solver import ExchangeStructure
from kidneylink.solution_validation import validate_solution


@dataclass
class RandomizedResult:
    """Result returned by the randomized kidney exchange solver."""

    decision: bool
    attempts: int
    elapsed_seconds: float
    successful_seed: Optional[int]
    structures: Optional[List[ExchangeStructure]] = None
    validation_passed: bool = False

    @property
    def status(self) -> str:
        return "YES" if self.decision else "NO"

    @property
    def patients_covered(self) -> int:
        """Return the total number of patients covered."""
        if not self.structures:
            return 0

        return sum(
            structure.patient_count
            for structure in self.structures
        )


def solve_randomized(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    target: int,
    max_cycle_length: int,
    max_path_length: int,
    repetitions: int = 100,
    base_seed: int = 42,
) -> RandomizedResult:
    """
    Run randomized color-coding with witness reconstruction
    and independent validation.

    YES means a valid exchange covering at least target patient pairs
    was reconstructed.

    NO means no valid witness was found within the repetition budget.
    Because this is a randomized algorithm, NO is not an absolute proof
    that no feasible exchange exists.
    """

    # -----------------------------------------------------
    # 1. Validate inputs
    # -----------------------------------------------------

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if target <= 0:
        raise ValueError("Target must be positive.")

    if repetitions <= 0:
        raise ValueError("Repetitions must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

    if not altruistic_donors.issubset(graph.nodes):
        raise ValueError("Unknown altruistic donor.")

    for vertex, data in graph.nodes(data=True):
        node_type = data.get("node_type")

        if node_type not in ("pair", "altruistic"):
            raise ValueError(
                f"Invalid or missing node_type for vertex: {vertex}"
            )

        if node_type == "altruistic":
            if vertex not in altruistic_donors:
                raise ValueError(
                    f"Altruistic vertex {vertex} is missing "
                    "from altruistic_donors."
                )
            if graph.in_degree(vertex) != 0:
                raise ValueError(
                    f"Altruistic donor {vertex} cannot have incoming edges."
                )
        elif vertex in altruistic_donors:
            raise ValueError(
                f"Patient-pair vertex {vertex} is incorrectly listed "
                "as an altruistic donor."
            )

    if nx.number_of_selfloops(graph) > 0:
        raise ValueError("Self-loops are not allowed.")

    for donor_vertex, recipient_vertex in graph.edges:
        if graph.nodes[recipient_vertex].get("node_type") != "pair":
            raise ValueError(
                f"Invalid compatibility edge: {donor_vertex} "
                f"-> {recipient_vertex}. Recipients must be patient pairs."
            )

    patient_pair_count = sum(
        1
        for _, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    )

    # No solution can cover more patient pairs than exist.
    # Return a definite NO without spending randomized attempts.
    if target > patient_pair_count:
        return RandomizedResult(
            decision=False,
            attempts=0,
            elapsed_seconds=0.0,
            successful_seed=None,
            structures=None,
            validation_passed=False,
        )

    start = perf_counter()

    # -----------------------------------------------------
    # 2. Try independent random colorings
    # -----------------------------------------------------

    for attempt in range(repetitions):
        seed = base_seed + attempt

        coloring = assign_random_colors(
            graph.nodes,
            target,
            seed=seed,
        )

        # -------------------------------------------------
        # 3. Find and reconstruct actual exchange structures
        # -------------------------------------------------

        structures = solve_coloring_instance_with_witness(
            graph=graph,
            altruistic_donors=altruistic_donors,
            coloring=coloring,
            target=target,
            max_cycle_length=max_cycle_length,
            max_path_length=max_path_length,
        )

        if structures is None:
            continue

        # -------------------------------------------------
        # 4. Independently validate the reconstructed result
        # -------------------------------------------------

        validation_passed = validate_solution(
            graph=graph,
            altruistic_donors=altruistic_donors,
            structures=structures,
            target=target,
            max_cycle_length=max_cycle_length,
            max_path_length=max_path_length,
        )

        if not validation_passed:
            raise RuntimeError(
                "The randomized solver reconstructed a solution "
                "that failed independent validation. "
                f"Seed: {seed}"
            )

        # -------------------------------------------------
        # 5. Return the validated YES result
        # -------------------------------------------------

        return RandomizedResult(
            decision=True,
            attempts=attempt + 1,
            elapsed_seconds=perf_counter() - start,
            successful_seed=seed,
            structures=structures,
            validation_passed=True,
        )

    # -----------------------------------------------------
    # 6. No witness found within the repetition budget
    # -----------------------------------------------------

    return RandomizedResult(
        decision=False,
        attempts=repetitions,
        elapsed_seconds=perf_counter() - start,
        successful_seed=None,
        structures=None,
        validation_passed=False,
    )
