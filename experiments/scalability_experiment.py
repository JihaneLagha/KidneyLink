
import csv
import random
import tracemalloc

from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev
from time import perf_counter

import networkx as nx

from kidneylink.exact_solver import solve_exact
from kidneylink.randomized_solver import solve_randomized
from kidneylink.solution_validation import validate_solution


# =========================================================
# EXPERIMENTAL CONFIGURATION
# =========================================================

PAIR_COUNTS = [6, 8, 10, 15, 20, 25, 30, 40]

EDGE_PROBABILITIES = [0.15, 0.30, 0.50]

TARGET_VALUES = [2, 3, 4]

# Keep 2 for the initial validation run.
# Increase to 10 for intermediate experiments.
# Increase to 20 or 30 for final research experiments.
TRIALS_PER_CONFIGURATION = 10

RANDOMIZED_REPETITIONS = 100

MAX_CYCLE_LENGTH = 3
MAX_PATH_LENGTH = 3

# Exact solver is used only on small instances.
MAX_EXACT_PAIRS = 8

BASE_SEED = 4026

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "results"

RAW_FILE = OUTPUT_DIR / "scalability_trials_corrected.csv"
SUMMARY_FILE = OUTPUT_DIR / "scalability_summary_corrected.csv"

# =========================================================
# STATISTICAL HELPERS
# =========================================================

def safe_stdev(values):
    """Return sample standard deviation when possible."""

    values = list(values)

    if len(values) < 2:
        return ""

    return stdev(values)


def safe_mean(values):
    """Return mean or an empty value when no observations exist."""

    values = list(values)

    if not values:
        return ""

    return mean(values)


def safe_median(values):
    """Return median or an empty value when no observations exist."""

    values = list(values)

    if not values:
        return ""

    return median(values)


def percentage(numerator, denominator):
    """Calculate a percentage safely."""

    if denominator == 0:
        return ""

    return 100.0 * numerator / denominator


# =========================================================
# GRAPH GENERATION
# =========================================================

def generate_kidney_graph(
    seed,
    pair_count,
    edge_probability,
):
    rng = random.Random(seed)

    graph = nx.DiGraph()

    pairs = [
        f"P{i}"
        for i in range(1, pair_count + 1)
    ]

    donor_count = min(
        2,
        max(1, pair_count // 10),
    )

    donors = [
        f"A{i}"
        for i in range(1, donor_count + 1)
    ]

    for pair in pairs:
        graph.add_node(pair, node_type="pair")

    for donor in donors:
        graph.add_node(donor, node_type="altruistic")

    # Pair-to-pair compatibility edges.
    for source in pairs:
        for destination in pairs:

            if source == destination:
                continue

            if rng.random() < edge_probability:
                graph.add_edge(source, destination)

    # Altruistic donor compatibility edges.
    for donor in donors:
        for pair in pairs:

            if rng.random() < edge_probability:
                graph.add_edge(donor, pair)

    return graph, set(donors)


def calculate_actual_edge_density(graph, donors):
    """
    Calculate realized directed edge density.

    Possible edges include:
    - Pair-to-pair edges, excluding self-loops.
    - Altruistic donor-to-pair edges.

    Edges entering altruistic donors are excluded because
    they are not part of the generated compatibility model.
    """

    pair_count = sum(
        data.get("node_type") == "pair"
        for _, data in graph.nodes(data=True)
    )

    donor_count = len(donors)

    possible_edges = (
        pair_count * (pair_count - 1)
        + donor_count * pair_count
    )

    if possible_edges == 0:
        return 0.0

    return graph.number_of_edges() / possible_edges


# =========================================================
# EXACT REFERENCE SOLVER
# =========================================================

def run_exact_reference(graph, donors):

    start = perf_counter()

    result = solve_exact(
        graph=graph,
        altruistic_donors=donors,
        max_cycle_length=MAX_CYCLE_LENGTH,
        max_path_length=MAX_PATH_LENGTH,
    )

    elapsed = perf_counter() - start

    return result, elapsed


# =========================================================
# RANDOMIZED SOLVER WITH MEMORY MEASUREMENT
# =========================================================


def run_randomized_measurement(
    graph,
    donors,
    target,
    seed,
):
    """
    Measure execution time and Python memory separately.

    Runtime is measured without tracemalloc overhead.
    Memory is measured in a separate deterministic execution.
    """

    solver_arguments = {
        "graph": graph,
        "altruistic_donors": donors,
        "target": target,
        "max_cycle_length": MAX_CYCLE_LENGTH,
        "max_path_length": MAX_PATH_LENGTH,
        "repetitions": RANDOMIZED_REPETITIONS,
        "base_seed": seed,
    }

    # -------------------------------------------------
    # 1. Measure runtime without memory instrumentation
    # -------------------------------------------------

    start = perf_counter()

    result = solve_randomized(**solver_arguments)

    elapsed = perf_counter() - start

    # -------------------------------------------------
    # 2. Measure peak Python memory independently
    # -------------------------------------------------

    tracemalloc.start()

    try:
        memory_result = solve_randomized(**solver_arguments)

        _, peak_memory = tracemalloc.get_traced_memory()

    finally:
        tracemalloc.stop()

    # -------------------------------------------------
    # 3. Ensure both executions are reproducible
    # -------------------------------------------------

    if (
        result.decision != memory_result.decision
        or result.attempts != memory_result.attempts
        or result.successful_seed != memory_result.successful_seed
        or result.structures != memory_result.structures
    ):
        raise RuntimeError(
            "Runtime and memory measurements produced "
            "different randomized solver results."
        )

    return (
        result,
        elapsed,
        peak_memory / (1024 * 1024),
    )


# =========================================================
# INDEPENDENT SOLUTION VALIDATION
# =========================================================

def validate_randomized_result(
    graph,
    donors,
    target,
    result,
):

    if not result.decision:

        if result.structures is not None:
            raise AssertionError(
                "A NO result unexpectedly contains structures."
            )

        if result.validation_passed:
            raise AssertionError(
                "A NO result cannot report a validated solution."
            )

        return False

    if not result.structures:
        raise AssertionError(
            "A YES result has no reconstructed structures."
        )

    independently_validated = validate_solution(
        graph=graph,
        altruistic_donors=donors,
        structures=result.structures,
        target=target,
        max_cycle_length=MAX_CYCLE_LENGTH,
        max_path_length=MAX_PATH_LENGTH,
    )

    if not independently_validated:
        raise AssertionError(
            "Independent validation failed for a YES result."
        )

    if not result.validation_passed:
        raise AssertionError(
            "The randomized solver did not report validation success."
        )

    if result.patients_covered < target:
        raise AssertionError(
            "The reconstructed solution does not cover the target."
        )

    return True


# =========================================================
# EXPERIMENTAL MAIN
# =========================================================

def run_experiment():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_records = []

    statistics = defaultdict(list)

    total_experiments = (
        len(PAIR_COUNTS)
        * len(EDGE_PROBABILITIES)
        * len(TARGET_VALUES)
        * TRIALS_PER_CONFIGURATION
    )

    completed = 0

    print("=" * 80)
    print("KIDNEYLINK SCALABILITY EXPERIMENT")
    print("=" * 80)

    print(f"Graph sizes: {PAIR_COUNTS}")
    print(f"Edge probabilities: {EDGE_PROBABILITIES}")
    print(f"Targets: {TARGET_VALUES}")
    print(f"Trials/configuration: {TRIALS_PER_CONFIGURATION}")
    print(f"Randomized repetitions: {RANDOMIZED_REPETITIONS}")
    print(f"Exact solver limit: {MAX_EXACT_PAIRS} pairs")

    # -----------------------------------------------------
    # 1. Generate each graph only once.
    # -----------------------------------------------------

    for pair_count in PAIR_COUNTS:

        for density_index, probability in enumerate(
            EDGE_PROBABILITIES
        ):

            for trial in range(
                1,
                TRIALS_PER_CONFIGURATION + 1,
            ):

                # Target is deliberately excluded.
                # All targets use the same graph.
                graph_seed = (
                    BASE_SEED
                    + pair_count * 100000
                    + density_index * 1000
                    + trial
                )

                graph, donors = generate_kidney_graph(
                    seed=graph_seed,
                    pair_count=pair_count,
                    edge_probability=probability,
                )

                actual_density = calculate_actual_edge_density(
                    graph,
                    donors,
                )

                # -------------------------------------------------
                # 2. Run exact reference only once per graph.
                # -------------------------------------------------

                exact_result = None
                exact_elapsed = None

                if pair_count <= MAX_EXACT_PAIRS:

                    exact_result, exact_elapsed = (
                        run_exact_reference(
                            graph,
                            donors,
                        )
                    )

                # -------------------------------------------------
                # 3. Evaluate every target on the same graph.
                # -------------------------------------------------

                for target in TARGET_VALUES:

                    completed += 1

                    exact_decision = None

                    if exact_result is not None:
                        exact_decision = (
                            exact_result.maximum_patients >= target
                        )

                    randomized_seed = (
                        BASE_SEED
                        + pair_count * 1000000
                        + density_index * 10000
                        + target * 100
                        + trial
                    )

                    (
                        randomized_result,
                        randomized_elapsed,
                        peak_memory,
                    ) = run_randomized_measurement(
                        graph=graph,
                        donors=donors,
                        target=target,
                        seed=randomized_seed,
                    )

                    randomized_decision = (
                        randomized_result.decision
                    )

                    # -------------------------------------------------
                    # 4. Independently validate the randomized solution.
                    # -------------------------------------------------

                    validation_passed = validate_randomized_result(
                        graph=graph,
                        donors=donors,
                        target=target,
                        result=randomized_result,
                    )

                    # -------------------------------------------------
                    # 5. Compare against exact reference.
                    # -------------------------------------------------

                    false_positive = (
                        randomized_decision
                        and exact_decision is False
                    )

                    false_negative = (
                        not randomized_decision
                        and exact_decision is True
                    )

                    agreement = (
                        randomized_decision == exact_decision
                        if exact_decision is not None
                        else None
                    )

                    if false_positive:
                        raise AssertionError(
                            "Randomized solver returned YES "
                            "while exact solver confirmed NO. "
                            f"Pairs={pair_count}, "
                            f"Target={target}, "
                            f"Trial={trial}"
                        )

                    # -------------------------------------------------
                    # 6. Extract solution characteristics.
                    # -------------------------------------------------

                    structures = (
                        randomized_result.structures or []
                    )

                    cycle_count = sum(
                        s.structure_type == "cycle"
                        for s in structures
                    )

                    path_count = sum(
                        s.structure_type == "path"
                        for s in structures
                    )

                    patients_covered = (
                        randomized_result.patients_covered
                    )

                    # -------------------------------------------------
                    # 7. Record experimental results.
                    # -------------------------------------------------

                    record = {
                        "pair_count": pair_count,
                        "donor_count": len(donors),
                        "vertex_count": graph.number_of_nodes(),
                        "edge_count": graph.number_of_edges(),

                        # Configured probability and realized density.
                        "edge_probability": probability,
                        "edge_density": probability,
                        "actual_edge_density": actual_density,

                        "target": target,
                        "trial": trial,
                        "graph_seed": graph_seed,
                        "randomized_seed": randomized_seed,

                        "max_cycle_length": MAX_CYCLE_LENGTH,
                        "max_path_length": MAX_PATH_LENGTH,
                        "repetition_budget": RANDOMIZED_REPETITIONS,

                        "randomized_decision": randomized_decision,
                        "randomized_attempts": randomized_result.attempts,
                        "randomized_elapsed_seconds": randomized_elapsed,

                        # Python-traced memory, not total process memory.
                        "peak_python_memory_mb": peak_memory,

                        "patients_covered": patients_covered,
                        "number_of_structures": len(structures),
                        "number_of_cycles": cycle_count,
                        "number_of_altruistic_paths": path_count,

                        "validation_passed": validation_passed,

                        "exact_maximum_patients": (
                            exact_result.maximum_patients
                            if exact_result is not None
                            else ""
                        ),

                        "exact_decision": (
                            exact_decision
                            if exact_decision is not None
                            else ""
                        ),

                        "exact_elapsed_seconds": (
                            exact_elapsed
                            if exact_elapsed is not None
                            else ""
                        ),

                        "agreement": (
                            agreement
                            if agreement is not None
                            else ""
                        ),

                        "false_positive": false_positive,
                        "false_negative": false_negative,
                    }

                    raw_records.append(record)

                    config_key = (
                        pair_count,
                        probability,
                        target,
                    )

                    statistics[config_key].append(record)

                    print(
                        f"[{completed:03d}/{total_experiments}] "
                        f"Pairs={pair_count:2d} "
                        f"Probability={probability:.2f} "
                        f"ActualDensity={actual_density:.3f} "
                        f"Target={target} "
                        f"Random={'YES' if randomized_decision else 'NO':3s} "
                        f"Patients={patients_covered:2d} "
                        f"Attempts={randomized_result.attempts:2d} "
                        f"Time={randomized_elapsed:.5f}s "
                        f"Memory={peak_memory:.3f}MB "
                        f"Valid={validation_passed}"
                    )

    # =====================================================
    # 8. SAVE RAW RESULTS
    # =====================================================

    if not raw_records:
        raise RuntimeError(
            "No experimental results were generated."
        )

    with RAW_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=raw_records[0].keys(),
        )

        writer.writeheader()
        writer.writerows(raw_records)

    # =====================================================
    # 9. GENERATE STATISTICAL SUMMARY
    # =====================================================

    summary_records = []

    for key, records in statistics.items():

        pair_count, probability, target = key

        exact_records = [
            row for row in records
            if row["agreement"] != ""
        ]

        feasible_records = [
            row for row in exact_records
            if row["exact_decision"] is True
        ]

        randomized_yes = [
            row for row in records
            if row["randomized_decision"]
        ]

        randomized_no = [
            row for row in records
            if not row["randomized_decision"]
        ]

        validated_yes = [
            row for row in randomized_yes
            if row["validation_passed"]
        ]

        runtime_values = [
            row["randomized_elapsed_seconds"]
            for row in records
        ]

        memory_values = [
            row["peak_python_memory_mb"]
            for row in records
        ]

        all_attempts = [
            row["randomized_attempts"]
            for row in records
        ]

        successful_attempts = [
            row["randomized_attempts"]
            for row in randomized_yes
        ]

        unsuccessful_attempts = [
            row["randomized_attempts"]
            for row in randomized_no
        ]

        summary_records.append({

            "pair_count": pair_count,

            "edge_probability": probability,

            # Backward-compatible column.
            "edge_density": probability,

            "average_actual_edge_density": mean(
                row["actual_edge_density"]
                for row in records
            ),

            "target": target,

            "trials": len(records),

            # Randomized decisions.
            "randomized_yes": len(randomized_yes),
            "randomized_no": len(randomized_no),

            "randomized_yes_rate_percent": percentage(
                len(randomized_yes),
                len(records),
            ),

            # Detection rate on instances proven feasible.
            "exact_feasible_trials": len(feasible_records),

            "randomized_detection_rate_on_feasible_percent": (
                percentage(
                    sum(
                        row["randomized_decision"]
                        for row in feasible_records
                    ),
                    len(feasible_records),
                )
            ),

            # Attempt statistics.
            "average_attempts": mean(all_attempts),

            "average_attempts_when_yes": safe_mean(
                successful_attempts
            ),

            "average_attempts_when_no": safe_mean(
                unsuccessful_attempts
            ),

            # Runtime statistics.
            "average_runtime_seconds": mean(runtime_values),

            "median_runtime_seconds": median(runtime_values),

            "runtime_std_seconds": safe_stdev(runtime_values),

            # Memory statistics.
            "average_peak_python_memory_mb": mean(memory_values),

            "median_peak_python_memory_mb": median(memory_values),

            "memory_std_mb": safe_stdev(memory_values),

            # Solution characteristics.
            "average_patients_covered": mean(
                row["patients_covered"]
                for row in records
            ),

            "average_patients_when_yes": safe_mean(
                row["patients_covered"]
                for row in randomized_yes
            ),

            "average_structures_when_yes": safe_mean(
                row["number_of_structures"]
                for row in randomized_yes
            ),

            "average_cycles_when_yes": safe_mean(
                row["number_of_cycles"]
                for row in randomized_yes
            ),

            "average_paths_when_yes": safe_mean(
                row["number_of_altruistic_paths"]
                for row in randomized_yes
            ),

            # Independent validation.
            "validation_success_rate_percent": percentage(
                len(validated_yes),
                len(randomized_yes),
            ),

            # Exact comparison.
            "exact_comparable_trials": len(exact_records),

            "exact_agreement_percent": percentage(
                sum(
                    row["agreement"] is True
                    for row in exact_records
                ),
                len(exact_records),
            ),

            "false_positives": sum(
                row["false_positive"]
                for row in records
            ),

            "false_negatives": sum(
                row["false_negative"]
                for row in records
            ),
        })

    with SUMMARY_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=summary_records[0].keys(),
        )

        writer.writeheader()
        writer.writerows(summary_records)

    # =====================================================
    # 10. FINAL REPORT
    # =====================================================

    print("\n" + "=" * 80)
    print("SCALABILITY EXPERIMENT SUMMARY")
    print("=" * 80)

    print(
        f"Total randomized executions: {len(raw_records)}"
    )

    print(
        "Randomized YES decisions: "
        + str(sum(
            row["randomized_decision"]
            for row in raw_records
        ))
    )

    print(
        "Validated YES decisions: "
        + str(sum(
            row["validation_passed"]
            for row in raw_records
        ))
    )

    print(
        "Exact comparisons: "
        + str(sum(
            row["agreement"] != ""
            for row in raw_records
        ))
    )

    print(
        "False positives: "
        + str(sum(
            row["false_positive"]
            for row in raw_records
        ))
    )

    print(
        "False negatives: "
        + str(sum(
            row["false_negative"]
            for row in raw_records
        ))
    )

    print(f"\nRaw results: {RAW_FILE}")
    print(f"Summary: {SUMMARY_FILE}")

    print("=" * 80)


if __name__ == "__main__":
    run_experiment()
