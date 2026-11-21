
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

from kidneylink.graph import KidneyExchangeGraph
from kidneylink.unified_solver import solve_kidney_exchange


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="KidneyLink",
    page_icon="🩺",
    layout="wide"
)

st.title("KidneyLink")
st.subheader("Kidney Exchange Optimization Platform")

st.write(
    "An interactive demonstration of randomized "
    "Fixed-Parameter Tractable algorithms using "
    "randomized color coding."
)


# --------------------------------------------------
# SAMPLE GRAPH GENERATION
# --------------------------------------------------

def build_scenario(scenario):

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
# GRAPH VISUALIZATION
# --------------------------------------------------

def display_graph(kidney_graph, structures=None):

    graph = kidney_graph.graph

    positions = nx.spring_layout(
        graph,
        seed=42,
        k=1.5
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    pair_nodes = [
        node for node, data in graph.nodes(data=True)
        if data["node_type"] == "pair"
    ]

    donor_nodes = list(kidney_graph.altruistic_donors)

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=pair_nodes,
        node_color="skyblue",
        node_size=1500,
        ax=ax
    )

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=donor_nodes,
        node_color="orange",
        node_shape="s",
        node_size=1500,
        ax=ax
    )

    nx.draw_networkx_edges(
        graph,
        positions,
        arrows=True,
        arrowsize=22,
        width=1.8,
        edge_color="gray",
        connectionstyle="arc3,rad=0.08",
        ax=ax
    )

    nx.draw_networkx_labels(
        graph,
        positions,
        font_size=11,
        font_weight="bold",
        ax=ax
    )

    ax.set_title(
        "Kidney Compatibility Network",
        fontsize=14
    )

    ax.axis("off")

    st.pyplot(fig)

    plt.close(fig)


# --------------------------------------------------
# SIDEBAR CONFIGURATION
# --------------------------------------------------

st.sidebar.header("Experiment Configuration")

scenario = st.sidebar.selectbox(
    "Select demonstration scenario",
    [
        "Mixed exchanges",
        "Single exchange cycle",
        "No feasible exchange"
    ]
)

method = st.sidebar.selectbox(
    "Algorithm",
    ["randomized", "exact"]
)

target = st.sidebar.number_input(
    "Target number of patients",
    min_value=1,
    max_value=20,
    value=4
)

max_cycle = st.sidebar.slider(
    "Maximum cycle length",
    min_value=2,
    max_value=5,
    value=3
)

max_path = st.sidebar.slider(
    "Maximum altruistic path length (edges)",
    min_value=1,
    max_value=5,
    value=3
)

repetitions = st.sidebar.number_input(
    "Randomized repetitions",
    min_value=1,
    max_value=1000,
    value=100
)

seed = st.sidebar.number_input(
    "Random seed",
    min_value=0,
    max_value=100000,
    value=42
)


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

kidney_graph = build_scenario(scenario)

summary = kidney_graph.summary()

st.markdown("---")

st.header("1. Compatibility Network")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Patient pairs",
    summary["patient_donor_pairs"]
)

col2.metric(
    "Altruistic donors",
    summary["altruistic_donors"]
)

col3.metric(
    "Compatibility edges",
    summary["compatibility_edges"]
)

display_graph(kidney_graph)


# --------------------------------------------------
# ALGORITHM EXECUTION
# --------------------------------------------------

st.markdown("---")

st.header("2. Execute KidneyLink Algorithm")

st.write(
    f"Selected algorithm: **{method.upper()}**"
)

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
                seed=int(seed)
            )

        st.markdown("---")

        st.header("3. Algorithm Results")

        col1, col2 = st.columns(2)

        col1.metric(
            "Decision",
            result.status
        )

        col2.metric(
            "Execution time",
            f"{result.elapsed_seconds:.6f} seconds"
        )

        # ------------------------------------------
        # EXACT ALGORITHM RESULTS
        # ------------------------------------------

        if method == "exact":

            structures = result.exact_solution.structures

            covered = result.maximum_patients

            st.metric(
                "Maximum patients covered",
                covered
            )

            if result.decision:

                st.success(
                    "A feasible exchange solution was found "
                    "by the exact solver."
                )

            else:

                st.warning(
                    "The exact solver confirms that the "
                    "specified target cannot be reached."
                )

        # ------------------------------------------
        # RANDOMIZED ALGORITHM RESULTS
        # ------------------------------------------

        else:

            randomized = result.randomized_result

            structures = randomized.structures or []

            covered = randomized.patients_covered

            col1, col2 = st.columns(2)

            col1.metric(
                "Patients covered",
                covered
            )

            col2.metric(
                "Randomized attempts",
                randomized.attempts
            )

            st.write(
                f"Successful seed: "
                f"{randomized.successful_seed}"
            )

            st.write(
                f"Independent validation: "
                f"{randomized.validation_passed}"
            )

            if result.decision:

                st.success(
                    "A valid exchange solution was reconstructed."
                )

            else:

                st.warning(
                    "No valid solution was found within the "
                    "configured repetition budget. This does "
                    "not prove infeasibility."
                )

        # ------------------------------------------
        # RECONSTRUCTED EXCHANGE STRUCTURES
        # ------------------------------------------

        st.subheader("Reconstructed Exchange Structures")

        if structures:

            for index, structure in enumerate(
                structures,
                start=1
            ):

                st.write(
                    f"**Exchange {index}: "
                    f"{structure.structure_type.upper()}**"
                )

                st.write(
                    " → ".join(map(str, structure.vertices))
                )

                st.write(
                    f"Patients covered: {structure.patient_count}"
                )

        else:

            st.info(
                "No exchange structures were returned."
            )

        # ------------------------------------------
        # EXACT SOLVER COMPARISON
        # ------------------------------------------

        if method == "randomized" and (
            kidney_graph.number_of_vertices <= 10
        ):

            st.markdown("---")

            st.subheader("Exact Solver Comparison")

            with st.spinner(
                "Running exact reference solver..."
            ):

                exact_result = solve_kidney_exchange(
                    graph=kidney_graph.graph,
                    altruistic_donors=kidney_graph.altruistic_donors,
                    target=int(target),
                    max_cycle_length=int(max_cycle),
                    max_path_length=int(max_path),
                    method="exact"
                )

            st.write(
                f"Exact maximum coverage: "
                f"**{exact_result.maximum_patients} patients**"
            )

            st.write(
                f"Exact decision: **{exact_result.status}**"
            )

            if result.decision == exact_result.decision:

                st.success(
                    "Both algorithms returned the same "
                    "decision for this instance."
                )

            else:

                st.warning(
                    "The randomized and exact decisions differ. "
                    "Investigate the randomized result and "
                    "repetition budget."
                )

    except Exception as error:

        st.error(
            f"Execution error: {error}"
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.caption(
    "KidneyLink | CMPS641 – Design and Analysis of Algorithms"
)
