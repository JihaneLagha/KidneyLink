
from dataclasses import dataclass, field
from time import perf_counter
from typing import Hashable, Optional, Set, List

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

    # Actual reconstructed exchange structures.
    structures: Optional[List[ExchangeStructure]] = None

    # True only when the reconstructed solution passes
    # independent solution validation.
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
    Run the randomized color-coding algorithm with
    actual solution reconstruction and independent validation.

    A YES result means that:

    1. A feasible solution covering at least target patients
       was reconstructed.
    2. The reconstructed structures are vertex-disjoint.
    3. Every exchange structure satisfies the graph constraints.
    4. Independent solution validation passed.

    A NO result means that no valid solution was found
    within the configured number of random colorings.

    A NO result is not an absolute proof of infeasibility.
    """

    # -----------------------------------------------------
    # 1. Validate input parameters
    # -----------------------------------------------------

    if target <= 0:
        raise ValueError("Target must be positive.")

    if repetitions <= 0:
        raise ValueError("Repetitions must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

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
        # 3. Find and reconstruct the actual exchanges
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
        # 5. Return the validated solution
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
    # 6. No solution found within the repetition budget
    # -----------------------------------------------------

    return RandomizedResult(
        decision=False,
        attempts=repetitions,
        elapsed_seconds=perf_counter() - start,
        successful_seed=None,
        structures=None,
        validation_passed=False,
    )
