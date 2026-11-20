
import csv
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import networkx as nx

from kidneylink.exact_solver import solve_exact
from kidneylink.randomized_solver import solve_randomized


# =========================================================
# EXPERIMENTAL CONFIGURATION
# =========================================================

CONFIGURATIONS = [
    {"pair_count": 6, "edge_probability": 0.15, "target": 2},
    {"pair_count": 6, "edge_probability": 0.15, "target": 3},
    {"pair_count": 6, "edge_probability": 0.15, "target": 4},
    {"pair_count": 8, "edge_probability": 0.15, "target": 4},
    {"pair_count": 10, "edge_probability": 0.15, "target": 4},
]

GRAPH_INSTANCES_PER_CONFIGURATION = 10

DONOR_COUNT = 1

REPETITION_BUDGETS = [10, 25, 50, 100, 200]

MAX_CYCLE_LENGTH = 3
MAX_PATH_LENGTH = 3

BASE_SEED = 5026

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "results"

RAW_FILE = OUTPUT_DIR / "repetition_sensitivity_sparse_trials.csv"

SUMMARY_FILE = OUTPUT_DIR / "repetition_sensitivity_sparse_summary.csv"


# =========================================================
# RANDOM KIDNEY GRAPH GENERATION
# =========================================================

def generate_kidney_graph(
    seed,
    pair_count,
    donor_count,
    edge_probability,
):
    rng = random.Random(seed)

    graph = nx.DiGraph()

    pairs = [
        f"P{i}"
        for i in range(1, pair_count + 1)
    ]

    donors = [
        f"A{i}"
        for i in range(1, donor_count + 1)
    ]

    for pair in pairs:
        graph.add_node(pair, node_type="pair")

    for donor in donors:
        graph.add_node(donor, node_type="altruistic")

    # Compatibility between patient-donor pairs.
    for source in pairs:
        for destination in pairs:

            if source == destination:
                continue

            if rng.random() < edge_probability:
                graph.add_edge(source, destination)

    # Compatibility between altruistic donors and pairs.
    for donor in donors:
        for pair in pairs:

            if rng.random() < edge_probability:
                graph.add_edge(donor, pair)

    return graph, set(donors)


# =========================================================
# EXPERIMENT EXECUTION
# =========================================================

def run_experiment():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_records = []

    statistics = defaultdict(
        lambda: {
            "total_trials": 0,
            "exact_feasible": 0,
            "exact_infeasible": 0,
            "randomized_yes": 0,
            "randomized_no": 0,
            "false_positives": 0,
            "false_negatives": 0,
            "validated_yes": 0,
            "attempts": [],
            "runtimes": [],
        }
    )

    total_instances = (
        len(CONFIGURATIONS)
        * GRAPH_INSTANCES_PER_CONFIGURATION
    )

    total_executions = (
        total_instances
        * len(REPETITION_BUDGETS)
    )

    execution_number = 0

    print("=" * 80)
    print("KIDNEYLINK SPARSE-GRAPH REPETITION SENSITIVITY")
    print("=" * 80)

    print(f"Configurations: {len(CONFIGURATIONS)}")
    print(f"Graph instances: {total_instances}")
    print(f"Repetition budgets: {REPETITION_BUDGETS}")
    print(f"Total randomized executions: {total_executions}")
    print(f"Altruistic donors per graph: {DONOR_COUNT}")
    print(f"Cycle limit: {MAX_CYCLE_LENGTH}")
    print(f"Path limit: {MAX_PATH_LENGTH}")

    # -----------------------------------------------------
    # 1. Iterate over the five difficult configurations
    # -----------------------------------------------------

    for config_index, config in enumerate(
        CONFIGURATIONS,
        start=1,
    ):

        pair_count = config["pair_count"]
        edge_probability = config["edge_probability"]
        target = config["target"]

        print("\n" + "-" * 80)

        print(
            f"CONFIGURATION {config_index}/{len(CONFIGURATIONS)} "
            f"| Pairs={pair_count} "
            f"| Density={edge_probability} "
            f"| Target={target}"
        )

        # -------------------------------------------------
        # 2. Generate independent graph instances
        # -------------------------------------------------

        for instance in range(
            1,
            GRAPH_INSTANCES_PER_CONFIGURATION + 1,
        ):

            graph_seed = (
                BASE_SEED
                + config_index * 100000
                + instance
            )

            graph, donors = generate_kidney_graph(
                seed=graph_seed,
                pair_count=pair_count,
                donor_count=DONOR_COUNT,
                edge_probability=edge_probability,
            )

            # -------------------------------------------------
            # 3. Obtain exact reference solution
            # -------------------------------------------------

            exact_result = solve_exact(
                graph=graph,
                altruistic_donors=donors,
                max_cycle_length=MAX_CYCLE_LENGTH,
                max_path_length=MAX_PATH_LENGTH,
            )

            exact_maximum = exact_result.maximum_patients

            exact_decision = (
                exact_maximum >= target
            )

            print(
                f"\nInstance {instance:02d}/"
                f"{GRAPH_INSTANCES_PER_CONFIGURATION} "
                f"| Exact={'YES' if exact_decision else 'NO'} "
                f"| Maximum={exact_maximum}"
            )

            # -------------------------------------------------
            # 4. Compare repetition budgets on the SAME graph
            # -------------------------------------------------

            trial_seed = (
                BASE_SEED
                + config_index * 1000000
                + instance * 1000
            )

            for budget in REPETITION_BUDGETS:

                execution_number += 1

                result = solve_randomized(
                    graph=graph,
                    altruistic_donors=donors,
                    target=target,
                    max_cycle_length=MAX_CYCLE_LENGTH,
                    max_path_length=MAX_PATH_LENGTH,
                    repetitions=budget,
                    base_seed=trial_seed,
                )

                randomized_decision = result.decision

                false_positive = (
                    randomized_decision
                    and not exact_decision
                )

                false_negative = (
                    exact_decision
                    and not randomized_decision
                )

                # -------------------------------------------------
                # 5. Verify reconstructed solutions
                # -------------------------------------------------

                if randomized_decision:

                    if not result.validation_passed:
                        raise AssertionError(
                            "Randomized YES was not validated."
                        )

                    if not result.structures:
                        raise AssertionError(
                            "Randomized YES has no structures."
                        )

                    if result.patients_covered < target:
                        raise AssertionError(
                            "Reconstructed solution does not "
                            "cover the requested target."
                        )

                if false_positive:
                    raise AssertionError(
                        "False positive detected: randomized "
                        "solver returned YES on an infeasible "
                        f"instance. Configuration={config_index}, "
                        f"instance={instance}, budget={budget}"
                    )

                # -------------------------------------------------
                # 6. Update statistics
                # -------------------------------------------------

                key = (
                    pair_count,
                    edge_probability,
                    target,
                    budget,
                )

                stats = statistics[key]

                stats["total_trials"] += 1

                if exact_decision:
                    stats["exact_feasible"] += 1
                else:
                    stats["exact_infeasible"] += 1

                if randomized_decision:
                    stats["randomized_yes"] += 1
                    stats["validated_yes"] += 1
                else:
                    stats["randomized_no"] += 1

                if false_positive:
                    stats["false_positives"] += 1

                if false_negative:
                    stats["false_negatives"] += 1

                stats["attempts"].append(result.attempts)

                stats["runtimes"].append(
                    result.elapsed_seconds
                )

                # -------------------------------------------------
                # 7. Save individual execution
                # -------------------------------------------------

                raw_records.append({
                    "configuration": config_index,
                    "instance": instance,
                    "graph_seed": graph_seed,
                    "trial_seed": trial_seed,
                    "pair_count": pair_count,
                    "donor_count": DONOR_COUNT,
                    "vertex_count": graph.number_of_nodes(),
                    "edge_count": graph.number_of_edges(),
                    "edge_probability": edge_probability,
                    "target": target,
                    "max_cycle_length": MAX_CYCLE_LENGTH,
                    "max_path_length": MAX_PATH_LENGTH,
                    "exact_maximum_patients": exact_maximum,
                    "exact_decision": exact_decision,
                    "repetition_budget": budget,
                    "randomized_decision": randomized_decision,
                    "attempts": result.attempts,
                    "elapsed_seconds": result.elapsed_seconds,
                    "patients_covered": result.patients_covered,
                    "validation_passed": result.validation_passed,
                    "false_positive": false_positive,
                    "false_negative": false_negative,
                    "successful_seed": result.successful_seed,
                })

                status = (
                    "FALSE NEGATIVE"
                    if false_negative
                    else "SUCCESS"
                    if exact_decision and randomized_decision
                    else "CORRECT NO"
                )

                print(
                    f"  [{execution_number:03d}/"
                    f"{total_executions}] "
                    f"Budget={budget:03d} "
                    f"| {status:14s} "
                    f"| Attempts={result.attempts:03d} "
                    f"| Time={result.elapsed_seconds:.4f}s"
                )

    # =====================================================
    # 8. SAVE RAW RESULTS
    # =====================================================

    if not raw_records:
        raise RuntimeError("No experimental records were generated.")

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
    # 9. CALCULATE SUMMARY STATISTICS
    # =====================================================

    summary_records = []

    print("\n" + "=" * 80)
    print("SPARSE-GRAPH REPETITION SENSITIVITY SUMMARY")
    print("=" * 80)

    for key in sorted(statistics):

        (
            pair_count,
            edge_probability,
            target,
            budget,
        ) = key

        stats = statistics[key]

        feasible = stats["exact_feasible"]
        infeasible = stats["exact_infeasible"]

        success_rate = (
            100 * stats["randomized_yes"] / feasible
            if feasible > 0
            else None
        )

        false_negative_rate = (
            100 * stats["false_negatives"] / feasible
            if feasible > 0
            else None
        )

        correct_no_rate = (
            100 * (
                infeasible - stats["false_positives"]
            ) / infeasible
            if infeasible > 0
            else None
        )

        average_attempts = mean(stats["attempts"])
        average_runtime = mean(stats["runtimes"])
        median_runtime = median(stats["runtimes"])

        record = {
            "pair_count": pair_count,
            "edge_probability": edge_probability,
            "target": target,
            "repetition_budget": budget,
            "total_trials": stats["total_trials"],
            "exact_feasible_trials": feasible,
            "exact_infeasible_trials": infeasible,
            "randomized_yes": stats["randomized_yes"],
            "randomized_no": stats["randomized_no"],
            "validated_yes": stats["validated_yes"],
            "success_rate_percent": success_rate,
            "correct_no_rate_percent": correct_no_rate,
            "false_positives": stats["false_positives"],
            "false_negatives": stats["false_negatives"],
            "false_negative_rate_percent": false_negative_rate,
            "average_attempts": average_attempts,
            "average_runtime_seconds": average_runtime,
            "median_runtime_seconds": median_runtime,
        }

        summary_records.append(record)

        success_display = (
            f"{success_rate:.2f}%"
            if success_rate is not None
            else "N/A"
        )

        print(
            f"Pairs={pair_count:02d} "
            f"| Target={target} "
            f"| Budget={budget:03d} "
            f"| Success={success_display:>7s} "
            f"| FN={stats['false_negatives']} "
            f"| Avg attempts={average_attempts:.2f} "
            f"| Avg time={average_runtime:.4f}s"
        )

    # =====================================================
    # 10. SAVE SUMMARY
    # =====================================================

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
    # 11. FINAL REPORT
    # =====================================================

    false_positives = sum(
        record["false_positive"]
        for record in raw_records
    )

    false_negatives = sum(
        record["false_negative"]
        for record in raw_records
    )

    validated_yes = sum(
        record["validation_passed"]
        for record in raw_records
    )

    print("\n" + "=" * 80)
    print("EXPERIMENT COMPLETED")
    print("=" * 80)

    print(f"Total executions: {len(raw_records)}")
    print(f"Validated YES results: {validated_yes}")
    print(f"False positives: {false_positives}")
    print(f"False negatives: {false_negatives}")

    print(f"\nRaw results: {RAW_FILE}")
    print(f"Summary: {SUMMARY_FILE}")

    print("=" * 80)


if __name__ == "__main__":
    run_experiment()
