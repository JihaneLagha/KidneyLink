
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# =========================================================
# PATHS AND INPUT DATA
# =========================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)

scalability = pd.read_csv(
    RESULTS / "scalability_trials_corrected.csv"
)

by_size = pd.read_csv(
    RESULTS / "final_scalability_by_size.csv"
)

by_configuration = pd.read_csv(
    RESULTS / "final_scalability_by_configuration.csv"
)

repetition = pd.read_csv(
    RESULTS / "final_repetition_analysis.csv"
)

# Calculate median memory directly from original trials.
memory_by_size = (
    scalability.groupby("pair_count")["peak_python_memory_mb"]
    .median()
    .reset_index(name="median_memory_mb")
)


def save_figure(filename):
    """Save a high-resolution PNG figure."""
    path = FIGURES / filename
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


# =========================================================
# FIGURE 1: SUCCESS RATE VS GRAPH SIZE
# =========================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

ax.plot(
    by_size["pair_count"],
    by_size["success_rate_percent"],
    marker="o",
    linewidth=2,
    markersize=7,
)

ax.set_title(
    "Randomized Solver Success Rate vs Graph Size",
    fontsize=13,
)

ax.set_xlabel("Number of Patient Pairs")
ax.set_ylabel("Randomized Success Rate (%)")

ax.set_xticks(by_size["pair_count"])
ax.set_ylim(0, 105)
ax.grid(True, alpha=0.3)

save_figure("figure_1_success_rate.png")


# =========================================================
# FIGURE 2: RUNTIME VS GRAPH SIZE
# =========================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

ax.plot(
    by_size["pair_count"],
    by_size["average_runtime_seconds"],
    marker="o",
    label="Average runtime",
)

ax.plot(
    by_size["pair_count"],
    by_size["median_runtime_seconds"],
    marker="s",
    label="Median runtime",
)

ax.set_title(
    "Randomized Solver Runtime vs Graph Size",
    fontsize=13,
)

ax.set_xlabel("Number of Patient Pairs")
ax.set_ylabel("Runtime (seconds)")

ax.set_xticks(by_size["pair_count"])
ax.set_yscale("log")
ax.grid(True, which="both", alpha=0.3)
ax.legend()

save_figure("figure_2_runtime.png")


# =========================================================
# FIGURE 2B: RUNTIME BY RANDOMIZED DECISION
# =========================================================

runtime_by_decision = scalability.copy()

runtime_by_decision["decision_label"] = (
    runtime_by_decision["randomized_decision"]
    .astype(str)
    .str.lower()
    .map({
        "true": "YES",
        "false": "NO"
    })
)

runtime_by_decision = (
    runtime_by_decision
    .groupby(["pair_count", "decision_label"])
    .agg(
        average_runtime_seconds=(
            "randomized_elapsed_seconds", "mean"
        ),
        median_runtime_seconds=(
            "randomized_elapsed_seconds", "median"
        ),
        executions=("randomized_decision", "count"),
    )
    .reset_index()
)

fig, ax = plt.subplots(figsize=(10, 6))

styles = {
    ("YES", "average_runtime_seconds"): {
        "marker": "o",
        "linestyle": "-",
        "label": "YES - Average"
    },
    ("YES", "median_runtime_seconds"): {
        "marker": "s",
        "linestyle": "--",
        "label": "YES - Median"
    },
    ("NO", "average_runtime_seconds"): {
        "marker": "o",
        "linestyle": "-",
        "label": "NO - Average"
    },
    ("NO", "median_runtime_seconds"): {
        "marker": "s",
        "linestyle": "--",
        "label": "NO - Median"
    },
}

for (decision, metric), style in styles.items():

    subset = runtime_by_decision[
        runtime_by_decision["decision_label"] == decision
    ]

    ax.plot(
        subset["pair_count"],
        subset[metric],
        marker=style["marker"],
        linestyle=style["linestyle"],
        linewidth=2,
        markersize=6,
        label=style["label"],
    )

ax.set_title(
    "Randomized Solver Runtime by Decision and Graph Size",
    fontsize=13,
)

ax.set_xlabel("Number of Patient Pairs")
ax.set_ylabel("Runtime (seconds)")

ax.set_xticks(sorted(runtime_by_decision["pair_count"].unique()))

ax.set_yscale("log")
ax.grid(True, which="both", alpha=0.3)
ax.legend()

save_figure("figure_2b_runtime_by_decision.png")


# =========================================================
# FIGURE 3: RANDOMIZED YES-DECISION RATE HEATMAPS
# =========================================================

targets = sorted(
    by_configuration["target"].unique()
)

pair_counts = sorted(
    by_configuration["pair_count"].unique()
)

densities = sorted(
    by_configuration["edge_probability"].unique()
)

fig, axes = plt.subplots(
    1,
    len(targets),
    figsize=(16, 7),
    sharey=True,
    constrained_layout=True,
)

if len(targets) == 1:
    axes = [axes]

image = None

for ax, target in zip(axes, targets):

    subset = by_configuration[
        by_configuration["target"] == target
    ]

    matrix = (
        subset.pivot(
            index="pair_count",
            columns="edge_probability",
            values="success_rate_percent",
        )
        .reindex(
            index=pair_counts,
            columns=densities,
        )
    )

    values = matrix.to_numpy(dtype=float)

    image = ax.imshow(
        values,
        aspect="auto",
        vmin=0,
        vmax=100,
    )

    ax.set_title(f"Target = {target} patients")

    ax.set_xlabel("Edge Probability")

    ax.set_xticks(range(len(densities)))
    ax.set_xticklabels(
        [f"{density:.2f}" for density in densities]
    )

    ax.set_yticks(range(len(pair_counts)))
    ax.set_yticklabels(pair_counts)

    # Display the measured percentage in every cell.
    for i in range(len(pair_counts)):
        for j in range(len(densities)):

            value = values[i, j]

            if not np.isnan(value):
                ax.text(
                    j,
                    i,
                    f"{value:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=8,
                )

axes[0].set_ylabel("Number of Patient Pairs")

fig.suptitle(
    "Randomized YES-Decision Rate by Graph Configuration",
    fontsize=14,
)

# Place the colorbar outside all three heatmaps.
fig.colorbar(
    image,
    ax=axes,
    label="YES-Decision Rate (%)",
    shrink=0.8,
    pad=0.04,
)

save_figure("figure_3_success_heatmaps.png")


# =========================================================
# FIGURE 4: REPETITION BUDGET SENSITIVITY
# =========================================================

budgets = repetition["repetition_budget"].to_numpy()

detection = repetition[
    "feasible_detection_rate_percent"
].to_numpy(dtype=float)

correct_no = repetition[
    "correct_no_rate_percent"
].to_numpy(dtype=float)

runtime = repetition[
    "average_runtime_seconds"
].to_numpy(dtype=float)

fig, axes = plt.subplots(
    2,
    1,
    figsize=(10, 9),
    sharex=True,
)

# ---------------------------------------------------------
# 4A. DECISION PERFORMANCE
# ---------------------------------------------------------

axes[0].plot(
    budgets,
    detection,
    marker="o",
    linewidth=2,
    markersize=8,
    label="Feasible detection rate",
    zorder=3,
)

axes[0].plot(
    budgets,
    correct_no,
    marker="s",
    linestyle="--",
    linewidth=2,
    markersize=6,
    label="Correct NO rate",
    zorder=4,
)

for x, y1, y2 in zip(budgets, detection, correct_no):

    if np.isclose(y1, y2):
        axes[0].annotate(
            f"Both: {y1:.0f}%",
            (x, y1),
            xytext=(0, -20),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )

axes[0].set_title(
    "Decision Performance vs Repetition Budget"
)

axes[0].set_ylabel("Rate (%)")
axes[0].set_ylim(80, 105)
axes[0].set_yticks([80, 85, 90, 95, 100])
axes[0].grid(True, alpha=0.3)
axes[0].legend()

# ---------------------------------------------------------
# 4B. COMPUTATIONAL COST
# ---------------------------------------------------------

axes[1].plot(
    budgets,
    runtime,
    marker="o",
    linewidth=2,
    markersize=7,
    label="Average runtime",
)

for x, y in zip(budgets, runtime):
    axes[1].annotate(
        f"{y:.3f}s",
        (x, y),
        xytext=(0, 8),
        textcoords="offset points",
        ha="center",
        fontsize=8,
    )

axes[1].set_title(
    "Computational Cost vs Repetition Budget"
)

axes[1].set_xlabel("Repetition Budget")
axes[1].set_ylabel("Average Runtime (seconds)")
axes[1].set_xticks(budgets)
axes[1].grid(True, alpha=0.3)
axes[1].legend()

fig.tight_layout()

save_figure("figure_4_repetition_sensitivity.png")


# =========================================================
# FIGURE 5: MEMORY CONSUMPTION VS GRAPH SIZE
# =========================================================

memory = by_size.merge(
    memory_by_size,
    on="pair_count",
    how="left",
)

fig, ax = plt.subplots(figsize=(9, 5.5))

ax.plot(
    memory["pair_count"],
    memory["average_memory_mb"],
    marker="o",
    label="Average peak memory",
)

ax.plot(
    memory["pair_count"],
    memory["median_memory_mb"],
    marker="s",
    label="Median peak memory",
)

ax.set_title(
    "Python Memory Consumption vs Graph Size",
    fontsize=13,
)

ax.set_xlabel("Number of Patient Pairs")
ax.set_ylabel("Peak Python Memory (MB)")

ax.set_xticks(memory["pair_count"])
ax.set_yscale("log")
ax.grid(True, which="both", alpha=0.3)
ax.legend()

save_figure("figure_5_memory.png")


# =========================================================
# COMPLETION
# =========================================================

print("\n" + "=" * 65)
print("KIDNEYLINK RESEARCH FIGURES GENERATED")
print("=" * 65)

for path in sorted(FIGURES.glob("figure_*.png")):
    print(f"{path.name}: {path.stat().st_size:,} bytes")

print(f"\nOutput directory: {FIGURES}")
print("Resolution: 300 DPI")
print("=" * 65)
