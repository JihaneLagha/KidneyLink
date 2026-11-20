from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

# =====================================================
# LOAD ORIGINAL EXPERIMENTAL DATA
# =====================================================

scalability = pd.read_csv(
    RESULTS / "scalability_trials_corrected.csv"
)

repetition = pd.read_csv(
    RESULTS / "repetition_sensitivity_sparse_trials.csv"
)

differential = pd.read_csv(
    RESULTS / "differential_results.csv"
)

additional_verification = pd.read_csv(
    RESULTS / "scalability_additional_exact_verification.csv"
)

def bool_column(series):
    """Convert CSV Boolean values safely."""
    return series.astype(str).str.lower().map({
        "true": True,
        "false": False
    })


# =====================================================
# 1. OVERALL SCALABILITY RESULTS
# =====================================================


# =====================================================
# 1. OVERALL SCALABILITY RESULTS
# =====================================================

scalability_yes = bool_column(
    scalability["randomized_decision"]
)

scalability_validated = bool_column(
    scalability["validation_passed"]
)

scalability_fp = bool_column(
    scalability["false_positive"]
).fillna(False)

scalability_fn = bool_column(
    scalability["false_negative"]
).fillna(False)

scalability_exact = bool_column(
    scalability["exact_decision"]
)

exact_available = scalability_exact.notna()

additional_exact = bool_column(
    additional_verification["exact_decision"]
)

additional_fp = bool_column(
    additional_verification["false_positive"]
).fillna(False)

additional_fn = bool_column(
    additional_verification["false_negative"]
).fillna(False)

# Combine original and additional exact comparisons.
total_exact_comparisons = (
    int(exact_available.sum())
    + int(additional_exact.notna().sum())
)

exact_feasible = (
    int(scalability_exact[exact_available].sum())
    + int(additional_exact.sum())
)

exact_infeasible = (
    total_exact_comparisons - exact_feasible
)

total_false_positives = (
    int(scalability_fp.sum())
    + int(additional_fp.sum())
)

total_false_negatives = (
    int(scalability_fn.sum())
    + int(additional_fn.sum())
)

exact_agreement_percent = round(
    100 * (
        total_exact_comparisons
        - total_false_positives
        - total_false_negatives
    ) / total_exact_comparisons,
    2
)

scalability_overall = pd.DataFrame([{
    "total_executions": len(scalability),
    "randomized_yes": int(scalability_yes.sum()),
    "randomized_no": int((~scalability_yes).sum()),
    "validated_yes": int(
        (scalability_yes & scalability_validated).sum()
    ),
    "exact_comparisons": total_exact_comparisons,
    "exact_feasible": exact_feasible,
    "exact_infeasible": exact_infeasible,
    "false_positives": total_false_positives,
    "false_negatives": total_false_negatives,
    "exact_agreement_percent": exact_agreement_percent,
}])


# =====================================================
# 2. SCALABILITY BY GRAPH SIZE
# =====================================================

# Original scalability measurements: 720 executions.
scalability_by_size = (
    scalability.assign(
        randomized_yes=scalability_yes.astype(int),
        validated_yes=(
            scalability_yes & scalability_validated
        ).astype(int),
        exact_available=exact_available.astype(int),
        exact_feasible=scalability_exact.fillna(False).astype(int),
        false_positive=scalability_fp.astype(int),
        false_negative=scalability_fn.astype(int),
    )
    .groupby("pair_count")
    .agg(
        executions=("pair_count", "count"),
        randomized_yes=("randomized_yes", "sum"),
        validated_yes=("validated_yes", "sum"),
        success_rate_percent=(
            "randomized_yes", lambda x: 100 * x.mean()
        ),
        average_attempts=("randomized_attempts", "mean"),
        average_runtime_seconds=(
            "randomized_elapsed_seconds", "mean"
        ),
        median_runtime_seconds=(
            "randomized_elapsed_seconds", "median"
        ),
        average_memory_mb=(
            "peak_python_memory_mb", "mean"
        ),
        exact_comparisons=("exact_available", "sum"),
        exact_feasible=("exact_feasible", "sum"),
        false_positives=("false_positive", "sum"),
        false_negatives=("false_negative", "sum"),
    )
    .reset_index()
)

# Additional exact verification: six existing 10-pair cases.
additional_by_size = (
    additional_verification.assign(
        exact_feasible=additional_exact.astype(int),
        false_positive=additional_fp.astype(int),
        false_negative=additional_fn.astype(int),
    )
    .groupby("pair_count")
    .agg(
        additional_exact_comparisons=("exact_decision", "count"),
        additional_exact_feasible=("exact_feasible", "sum"),
        additional_false_positives=("false_positive", "sum"),
        additional_false_negatives=("false_negative", "sum"),
    )
    .reset_index()
)

# Merge verification counts without changing execution counts.
scalability_by_size = scalability_by_size.merge(
    additional_by_size,
    on="pair_count",
    how="left"
)

additional_columns = [
    "additional_exact_comparisons",
    "additional_exact_feasible",
    "additional_false_positives",
    "additional_false_negatives",
]

scalability_by_size[additional_columns] = (
    scalability_by_size[additional_columns].fillna(0)
)

# Consolidated exact verification statistics.
scalability_by_size["exact_comparisons"] += (
    scalability_by_size["additional_exact_comparisons"]
)

scalability_by_size["exact_feasible"] += (
    scalability_by_size["additional_exact_feasible"]
)

scalability_by_size["false_positives"] += (
    scalability_by_size["additional_false_positives"]
)

scalability_by_size["false_negatives"] += (
    scalability_by_size["additional_false_negatives"]
)

scalability_by_size["exact_infeasible"] = (
    scalability_by_size["exact_comparisons"]
    - scalability_by_size["exact_feasible"]
)

scalability_by_size["exact_agreement_percent"] = (
    100 * (
        scalability_by_size["exact_comparisons"]
        - scalability_by_size["false_positives"]
        - scalability_by_size["false_negatives"]
    )
    / scalability_by_size["exact_comparisons"].replace(0, float("nan"))
)

# Remove intermediate columns from the final reporting table.
scalability_by_size = scalability_by_size.drop(
    columns=additional_columns
)


# =====================================================
# 3. SCALABILITY BY EDGE DENSITY AND TARGET
# =====================================================

scalability_by_configuration = (
    scalability.assign(
        randomized_yes=scalability_yes.astype(int)
    )
    .groupby([
        "pair_count",
        "edge_probability",
        "target"
    ])
    .agg(
        trials=("trial", "count"),
        randomized_yes=("randomized_yes", "sum"),
        success_rate_percent=(
            "randomized_yes", lambda x: 100 * x.mean()
        ),
        average_attempts=("randomized_attempts", "mean"),
        average_runtime_seconds=(
            "randomized_elapsed_seconds", "mean"
        ),
        average_memory_mb=(
            "peak_python_memory_mb", "mean"
        ),
    )
    .reset_index()
)


# =====================================================
# 4. REPETITION SENSITIVITY
# =====================================================

repetition_yes = bool_column(
    repetition["randomized_decision"]
)

repetition_exact = bool_column(
    repetition["exact_decision"]
)

repetition_fp = bool_column(
    repetition["false_positive"]
)

repetition_fn = bool_column(
    repetition["false_negative"]
)

repetition_analysis = (
    repetition.assign(
        randomized_yes=repetition_yes.astype(int),
        exact_feasible=repetition_exact.astype(int),
        false_positive=repetition_fp.astype(int),
        false_negative=repetition_fn.astype(int),
    )
    .groupby("repetition_budget")
    .agg(
        executions=("instance", "count"),
        exact_feasible_instances=("exact_feasible", "sum"),
        randomized_yes=("randomized_yes", "sum"),
        randomized_no=(
            "randomized_yes",
            lambda x: (x == 0).sum()
        ),
        false_positives=("false_positive", "sum"),
        false_negatives=("false_negative", "sum"),
        average_attempts=("attempts", "mean"),
        average_runtime_seconds=("elapsed_seconds", "mean"),
        median_runtime_seconds=("elapsed_seconds", "median"),
    )
    .reset_index()
)


# Calculate detection and correct rejection rates
# using the exact decision for each instance.

repetition_rates = []

for budget, group in repetition.groupby("repetition_budget"):

    exact = bool_column(group["exact_decision"])
    randomized = bool_column(group["randomized_decision"])

    feasible = exact
    infeasible = ~exact

    true_positives = (feasible & randomized).sum()
    true_negatives = (infeasible & ~randomized).sum()

    detection_rate = (
        100 * true_positives / feasible.sum()
        if feasible.sum() > 0 else None
    )

    correct_no_rate = (
        100 * true_negatives / infeasible.sum()
        if infeasible.sum() > 0 else None
    )

    repetition_rates.append({
        "repetition_budget": budget,
        "feasible_detection_rate_percent": detection_rate,
        "correct_no_rate_percent": correct_no_rate,
    })

repetition_analysis = repetition_analysis.merge(
    pd.DataFrame(repetition_rates),
    on="repetition_budget",
    how="left"
)


# =====================================================
# 5. DIFFERENTIAL TESTING
# =====================================================

differential_fp = bool_column(
    differential["false_positive"]
)

differential_fn = bool_column(
    differential["false_negative"]
)

differential_analysis = pd.DataFrame([{
    "total_instances": len(differential),
    "exact_feasible": int(
        bool_column(differential["exact_decision"]).sum()
    ),
    "exact_infeasible": int(
        (~bool_column(differential["exact_decision"])).sum()
    ),
    "false_positives": int(differential_fp.sum()),
    "false_negatives": int(differential_fn.sum()),
    "agreement_percent": round(
        100 * (
            len(differential)
            - differential_fp.sum()
            - differential_fn.sum()
        ) / len(differential), 2
    )
}])


# =====================================================
# 6. EXPORT TABLES
# =====================================================

outputs = {
    "final_scalability_overall.csv": scalability_overall,
    "final_scalability_by_size.csv": scalability_by_size,
    "final_scalability_by_configuration.csv":
        scalability_by_configuration,
    "final_repetition_analysis.csv": repetition_analysis,
    "final_differential_analysis.csv": differential_analysis,
}

for filename, dataframe in outputs.items():
    dataframe.to_csv(RESULTS / filename, index=False)


# =====================================================
# 7. DISPLAY RESULTS
# =====================================================

print("\n" + "=" * 70)
print("KIDNEYLINK - FINAL EXPERIMENTAL ANALYSIS")
print("=" * 70)

print("\n1. OVERALL SCALABILITY")
print(scalability_overall.to_string(index=False))

print("\n2. SCALABILITY BY GRAPH SIZE")
print(scalability_by_size.to_string(index=False))

print("\n3. SCALABILITY BY CONFIGURATION")
print(scalability_by_configuration.to_string(index=False))

print("\n4. REPETITION SENSITIVITY")
print(repetition_analysis.to_string(index=False))

print("\n5. DIFFERENTIAL TESTING")
print(differential_analysis.to_string(index=False))

print("\n" + "=" * 70)
print("ANALYSIS COMPLETED")
print("Generated files:")

for filename in outputs:
    print(RESULTS / filename)

print("=" * 70)