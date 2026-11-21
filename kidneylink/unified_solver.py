from dataclasses import dataclass
from time import perf_counter
from typing import Hashable, Literal, Optional, Set

import networkx as nx

from kidneylink.exact_solver import ExactSolution, solve_exact
from kidneylink.randomized_solver import RandomizedResult, solve_randomized
from kidneylink.solution_validation import validate_solution


SolverMethod = Literal["exact", "randomized"]


@dataclass
class KidneyLinkResult:
    """Unified result returned by the KidneyLink solver."""

    decision: bool
    method: SolverMethod
    target: int
    maximum_patients: Optional[int]
    elapsed_seconds: float
    exact_solution: Optional[ExactSolution] = None
    randomized_result: Optional[RandomizedResult] = None

    @property
    def status(self) -> str:
        return "YES" if self.decision else "NO"

    @property
    def successful(self) -> bool:
        return self.decision


def _validate_input(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    target: int,
    max_cycle_length: int,
    max_path_length: int,
    method: SolverMethod,
    repetitions: int,
) -> None:
    """Validate graph structure and solver parameters."""

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("Graph must be a NetworkX DiGraph.")

    if target <= 0:
        raise ValueError("Target must be positive.")

    if max_cycle_length < 0 or max_path_length < 0:
        raise ValueError("Length limits cannot be negative.")

    if method not in ("exact", "randomized"):
        raise ValueError(
            "Method must be either 'exact' or 'randomized'."
        )

    if method == "randomized" and repetitions <= 0:
        raise ValueError("Repetitions must be positive.")

    if not altruistic_donors.issubset(graph.nodes):
        raise ValueError("Unknown altruistic donor.")

    # Check vertex types and consistency of the donor set.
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

    # Every compatibility edge must terminate at a patient pair.
    for donor_vertex, recipient_vertex in graph.edges:
        if graph.nodes[recipient_vertex].get("node_type") != "pair":
            raise ValueError(
                f"Invalid compatibility edge: {donor_vertex} "
                f"-> {recipient_vertex}. Recipients must be patient pairs."
            )


def solve_kidney_exchange(
    graph: nx.DiGraph,
    altruistic_donors: Set[Hashable],
    target: int,
    max_cycle_length: int,
    max_path_length: int,
    method: SolverMethod = "randomized",
    repetitions: int = 100,
    seed: int = 42,
) -> KidneyLinkResult:
    """
    Unified interface for the exact and randomized KidneyLink algorithms.

    The exact method computes a maximum exchange and compares it with
    the requested target.

    The randomized method searches for a valid exchange covering at
    least the target within the configured number of colorings.
    A randomized NO is not a proof of infeasibility.
    """

    _validate_input(
        graph=graph,
        altruistic_donors=altruistic_donors,
        target=target,
        max_cycle_length=max_cycle_length,
        max_path_length=max_path_length,
        method=method,
        repetitions=repetitions,
    )

    # -----------------------------------------------------
    # Exact optimization mode
    # -----------------------------------------------------

    if method == "exact":
        start = perf_counter()

        solution = solve_exact(
            graph=graph,
            altruistic_donors=altruistic_donors,
            max_cycle_length=max_cycle_length,
            max_path_length=max_path_length,
        )

        decision = solution.maximum_patients >= target

        if decision:
            is_valid = validate_solution(
                graph=graph,
                altruistic_donors=altruistic_donors,
                structures=solution.structures,
                target=target,
                max_cycle_length=max_cycle_length,
                max_path_length=max_path_length,
            )

            if not is_valid:
                raise RuntimeError(
                    "Exact solver returned an invalid "
                    "kidney exchange solution."
                )

        return KidneyLinkResult(
            decision=decision,
            method="exact",
            target=target,
            maximum_patients=solution.maximum_patients,
            elapsed_seconds=perf_counter() - start,
            exact_solution=solution,
        )

    # -----------------------------------------------------
    # Randomized FPT decision mode
    # -----------------------------------------------------

    randomized = solve_randomized(
        graph=graph,
        altruistic_donors=altruistic_donors,
        target=target,
        max_cycle_length=max_cycle_length,
        max_path_length=max_path_length,
        repetitions=repetitions,
        base_seed=seed,
    )

    return KidneyLinkResult(
        decision=randomized.decision,
        method="randomized",
        target=target,
        maximum_patients=None,
        elapsed_seconds=randomized.elapsed_seconds,
        randomized_result=randomized,
    )
