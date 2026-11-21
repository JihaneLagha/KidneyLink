# --------------------------------------------------
# PYTHON IMPORT PATH
# --------------------------------------------------

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# IMPORTS
# --------------------------------------------------

import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from kidneylink.graph import KidneyExchangeGraph
from kidneylink.unified_solver import solve_kidney_exchange


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="KidneyLink",
    page_icon="ðŸ©º",
    layout="wide",
)

st.title("KidneyLink")
st.subheader("Kidney Exchange Optimization Platform")

st.write(
    "An interactive demonstration of exact and randomized "
    "Fixed-Parameter Tractable algorithms for kidney exchange, "
    "using randomized color coding."
)


# --------------------------------------------------
# SAMPLE GRAPH GENERATION
# --------------------------------------------------

def build_scenario(scenario):
    """Build one of the small, predefined demonstration instances."""

    kidney_graph = KidneyExchangeGraph()

    if scenario == "Mixed exchanges":
        for pair in ["P1", "P2", "P3", "P4", "P5", "P6"]:
            kidney_graph.add_pair(pair)

        kidney_graph.add_altruistic_donor("A1")

        edges = [
            ("P1", "P2"),
            ("P2", "P1"),
            ("P3", "P4"),
            ("P4", "P3"),
            ("A1", "P5"),
            ("P5", "P6"),
        ]

    elif scenario == "Single exchange cycle":
        for pair in ["P1", "P2", "P3"]:
            kidney_graph.add_pair(pair)

        edges = [
            ("P1", "P2"),
            ("P2", "P3"),
            ("P3", "P1"),
        ]

    else:
        for pair in ["P1", "P2", "P3", "P4"]:
            kidney_graph.add_pair(pair)

        edges = [
            ("P1", "P2"),
            ("P3", "P4"),
        ]

    for donor, recipient in edges:
        kidney_graph.add_compatibility(donor, recipient)

    kidney_graph.validate()
    return kidney_graph


# --------------------------------------------------
# SOLUTION EDGE EXTRACTION
# --------------------------------------------------

def get_solution_edges(structures):
    """
    Return the directed edges used by reconstructed structures.

    ExchangeStructure stores cycle vertices without repeating the
    first vertex at the end, so the closing edge is added here for
    visualization only. Altruistic paths are displayed as stored.
    """

    cycle_edges = set()
    path_edges = set()

    for structure in structures or []:
        vertices = list(structure.vertices)

        if len(vertices) < 2:
            continue

        if structure.structure_type == "cycle":
            cycle_edges.update(zip(vertices, vertices[1:]))
            cycle_edges.add((vertices[-1], vertices[0]))

        elif structure.structure_type == "path":
            path_edges.update(zip(vertices, vertices[1:]))

    return cycle_edges, path_edges


# --------------------------------------------------
# GRAPH VISUALIZATION
# --------------------------------------------------

def display_graph(kidney_graph, structures=None, title=None):
    """Display the compatibility graph and optionally highlight a solution."""

    graph = kidney_graph.graph
    cycle_edges, path_edges = get_solution_edges(structures)

    positions = nx.spring_layout(graph, seed=42, k=1.5)
    fig, ax = plt.subplots(figsize=(11, 6.5))

    pair_nodes = [
        node for node, data in graph.nodes(data=True)
        if data.get("node_type") == "pair"
    ]
    donor_nodes = list(kidney_graph.altruistic_donors)

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=pair_nodes,
        node_color="#B9DDF2",
        edgecolors="#28536B",
        linewidths=1.2,
        node_size=1550,
        ax=ax,
    )

    if donor_nodes:
        nx.draw_networkx_nodes(
            graph,
            positions,
            nodelist=donor_nodes,
            node_color="#FFD08A",
            edgecolors="#9A5B00",
            linewidths=1.2,
            node_shape="s",
            node_size=1550,
            ax=ax,
        )

    selected_edges = cycle_edges | path_edges
    unused_edges = [
        edge for edge in graph.edges
        if edge not in selected_edges
    ]

    if unused_edges:
        nx.draw_networkx_edges(
            graph,
            positions,
            edgelist=unused_edges,
            arrows=True,
            arrowsize=20,
            width=1.5,
            edge_color="#A7A7A7",
            alpha=0.75,
            connectionstyle="arc3,rad=0.08",
            ax=ax,
        )

    if cycle_edges:
        nx.draw_networkx_edges(
            graph,
            positions,
            edgelist=list(cycle_edges),
            arrows=True,
            arrowsize=24,
            width=3.0,
            edge_color="#16803C",
            connectionstyle="arc3,rad=0.08",
            ax=ax,
        )

    if path_edges:
        nx.draw_networkx_edges(
            graph,
            positions,
            edgelist=list(path_edges),
            arrows=True,
            arrowsize=24,
            width=3.0,
            edge_color="#7952A5",
            connectionstyle="arc3,rad=0.08",
            ax=ax,
        )

    nx.draw_networkx_labels(
        graph,
        positions,
        font_size=11,
        font_weight="bold",
        ax=ax,
    )

    legend_items = [
        Line2D(
            [0], [0], marker="o", color="w",
            markerfacecolor="#B9DDF2", markeredgecolor="#28536B",
            markersize=11, label="Patient-donor pair",
        ),
    ]

    if donor_nodes:
        legend_items.append(
            Line2D(
                [0], [0], marker="s", color="w",
                markerfacecolor="#FFD08A", markeredgecolor="#9A5B00",
                markersize=11, label="Altruistic donor",
            )
        )

    legend_items.extend([
        Line2D([0], [0], color="#A7A7A7", lw=1.8, label="Unused compatibility"),
        Line2D([0], [0], color="#16803C", lw=3, label="Selected cycle"),
        Line2D([0], [0], color="#7952A5", lw=3, label="Selected altruistic path"),
    ])

    ax.legend(handles=legend_items, loc="best", frameon=True, fontsize=9)
    ax.set_title(title or "Kidney Compatibility Network", fontsize=14)
    ax.axis("off")
    fig.tight_layout()

    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


# --------------------------------------------------
# EXCHANGE STRUCTURE PRESENTATION
# --------------------------------------------------

def display_structures(structures):
    """Display reconstructed cycles and altruistic paths clearly."""

    if not structures:
        st.info("No exchange structures were returned.")
        return

    total_covered = sum(
        structure.patient_count for structure in structures
    )

    for index, structure in enumerate(structures, start=1):
        vertices = list(structure.vertices)

        if structure.structure_type == "cycle":
            display_vertices = vertices + ([vertices[0]] if vertices else [])
            label = "CYCLE"
            explanation = (
                "Closed exchange: the final compatibility edge returns "
                "to the starting patient pair."
            )
        elif structure.structure_type == "path":
            display_vertices = vertices
            label = "ALTRUISTIC PATH"
            explanation = (
                "The altruistic donor starts the chain and is not counted "
                "as a transplanted patient."
            )
        else:
            display_vertices = vertices
            label = str(structure.structure_type).upper()
            explanation = ""

        st.markdown(f"**Exchange {index}: {label}**")
        st.markdown(" â†’ ".join(map(str, display_vertices)))

        if explanation:
            st.caption(explanation)

        st.caption(f"Patients covered: {structure.patient_count}")

    st.divider()
    st.metric("Total patients covered by reconstructed structures", total_covered)


# --------------------------------------------------
# SIDEBAR CONFIGURATION
# --------------------------------------------------

st.sidebar.header("Experiment Configuration")

scenario = st.sidebar.selectbox(
    "Select demonstration scenario",
    [
        "Mixed exchanges",
        "Single exchange cycle",
        "No feasible exchange",
    ],
)

method = st.sidebar.selectbox(
    "Algorithm",
    ["randomized", "exact"],
)

target = st.sidebar.number_input(
    "Target number of patients",
    min_value=1,
    max_value=20,
    value=4,
)

max_cycle = st.sidebar.slider(
    "Maximum cycle length",
    min_value=2,
    max_value=5,
    value=3,
)

max_path = st.sidebar.slider(
    "Maximum altruistic path length (edges)",
    min_value=1,
    max_value=5,
    value=3,
)

repetitions = st.sidebar.number_input(
    "Randomized repetitions",
    min_value=1,
    max_value=1000,
    value=100,
    disabled=(method == "exact"),
)

seed = st.sidebar.number_input(
    "Random seed",
    min_value=0,
    max_value=100000,
    value=42,
    disabled=(method == "exact"),
)


# --------------------------------------------------
# MAIN APPLICATION â€“ NETWORK
# --------------------------------------------------

kidney_graph = build_scenario(scenario)
summary = kidney_graph.summary()

st.markdown("---")
st.header("1. Compatibility Network")

col1, col2, col3 = st.columns(3)

col1.metric("Patient pairs", summary["patient_donor_pairs"])
col2.metric("Altruistic donors", summary["altruistic_donors"])
col3.metric("Compatibility edges", summary["compatibility_edges"])

display_graph(kidney_graph)


# --------------------------------------------------
# ALGORITHM EXECUTION
# --------------------------------------------------

st.markdown("---")
st.header("2. Execute KidneyLink Algorithm")
st.write(f"Selected algorithm: **{method.upper()}**")

if st.button("Run KidneyLink", type="primary"):

    try:
        with st.spinner("Executing algorithm..."):
            result = solve_kidney_exchange(
                graph=kidney_graph.graph,
                altruistic_donors=kidney_graph.altruistic_donors,
                target=int(target),
                max_cycle_length=int(max_cycle),
                max_path_length=int(max_path),
                method=method,
                repetitions=int(repetitions),
                seed=int(seed),
            )

        st.markdown("---")
        st.header("3. Algorithm Results")

        result_col1, result_col2, result_col3 = st.columns(3)

        result_col1.metric("Decision", result.status)
        result_col2.metric(
            "Execution time",
            f"{result.elapsed_seconds:.4f} s",
        )
        result_col3.metric("Requested target", int(target))

        structures = []

        if method == "exact":
            structures = result.exact_solution.structures
            covered = result.maximum_patients

            st.metric("Maximum patients covered", covered)

            if result.decision:
                st.success(
                    "The exact solver found an exchange solution "
                    "that reaches the requested target."
                )
            else:
                st.warning(
                    "The exact solver confirms that the specified "
                    "target cannot be reached under the configured "
                    "cycle and path length limits."
                )

        else:
            randomized = result.randomized_result
            structures = randomized.structures or []
            covered = randomized.patients_covered

            metric_col1, metric_col2 = st.columns(2)
            metric_col1.metric("Patients covered", covered)

            if randomized.attempts == 0 and int(target) > summary["patient_donor_pairs"]:
                attempts_label = "0 (search skipped)"
            else:
                attempts_label = str(randomized.attempts)

            metric_col2.metric("Randomized attempts", attempts_label)

            st.write(f"Successful seed: **{randomized.successful_seed}**")
            st.write(
                "Independent validation: "
                f"**{randomized.validation_passed}**"
            )

            if randomized.attempts == 0 and int(target) > summary["patient_donor_pairs"]:
                st.info(
                    "Randomized search was skipped because the target "
                    "exceeds the total number of patient pairs. "
                    "This is a definite infeasibility check, not a "
                    "failed random coloring."
                )
            elif result.decision:
                st.success(
                    "A valid exchange solution was reconstructed "
                    "and passed independent validation."
                )
            else:
                st.warning(
                    "No valid solution was found within the configured "
                    "repetition budget. For a randomized algorithm, "
                    "this result alone does not prove infeasibility."
                )

        # ------------------------------------------
        # RECONSTRUCTED EXCHANGE STRUCTURES
        # ------------------------------------------

        st.markdown("---")
        st.subheader("4. Reconstructed Exchange Structures")
        display_structures(structures)

        if structures:
            st.subheader("Solution Highlighted in Compatibility Network")
            display_graph(
                kidney_graph,
                structures=structures,
                title="Compatibility Network â€“ Selected Exchange Structures",
            )

        # ------------------------------------------
        # EXACT SOLVER COMPARISON
        # ------------------------------------------

        if method == "randomized" and kidney_graph.number_of_vertices <= 10:
            st.markdown("---")
            st.subheader("5. Exact Solver Comparison")

            with st.spinner("Running exact reference solver..."):
                exact_result = solve_kidney_exchange(
                    graph=kidney_graph.graph,
                    altruistic_donors=kidney_graph.altruistic_donors,
                    target=int(target),
                    max_cycle_length=int(max_cycle),
                    max_path_length=int(max_path),
                    method="exact",
                )

            compare_col1, compare_col2, compare_col3 = st.columns(3)
            compare_col1.metric(
                "Exact maximum coverage",
                exact_result.maximum_patients,
            )
            compare_col2.metric(
                "Exact decision",
                exact_result.status,
            )
            compare_col3.metric(
                "Randomized coverage",
                covered,
            )

            if result.decision == exact_result.decision:
                st.success(
                    "The randomized and exact algorithms agree on "
                    "the decision for this instance."
                )
            else:
                st.warning(
                    "The randomized and exact decisions differ. "
                    "A randomized NO can occur when no witness is found "
                    "within the configured repetition budget; it is not "
                    "a proof of infeasibility."
                )

            if result.decision:
                if covered <= exact_result.maximum_patients:
                    st.success(
                        "The randomized solution's coverage does not "
                        "exceed the exact optimum."
                    )
                else:
                    st.error(
                        "The randomized solution reports coverage above "
                        "the exact optimum. Investigate the solver output."
                    )

            st.caption(
                "The exact solver is used as a reference on these small "
                "demonstration instances. Its exhaustive search is intended "
                "for small validation graphs."
            )

    except Exception as error:
        st.error(f"Execution error: {error}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")
st.caption(
    "KidneyLink | CMPS641 â€“ Design and Analysis of Algorithms"
)

