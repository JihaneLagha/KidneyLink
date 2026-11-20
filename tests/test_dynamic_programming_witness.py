
import random

import networkx as nx

from kidneylink.dynamic_programming import (
    solve_coloring_instance,
    solve_coloring_instance_with_witness,
)

from kidneylink.solution_validation import validate_solution


def test_reconstruct_long_altruistic_path():

    g = nx.DiGraph()

    g.add_node("A1", node_type="altruistic")
    g.add_node("P1", node_type="pair")
    g.add_node("P2", node_type="pair")

    g.add_edges_from([
        ("A1", "P1"),
        ("P1", "P2"),
    ])

    coloring = {
        "A1": 0,
        "P1": 1,
        "P2": 2,
    }

    structures = solve_coloring_instance_with_witness(
        g, {"A1"}, coloring, 2, 2, 2
    )

    assert structures is not None
    assert len(structures) == 1
    assert structures[0].structure_type == "path"

    assert validate_solution(
        g, {"A1"}, structures, 2, 2, 2
    )


def test_reconstruct_long_exchange_cycle():

    g = nx.DiGraph()

    for p in ["P1", "P2"]:
        g.add_node(p, node_type="pair")

    g.add_edges_from([
        ("P1", "P2"),
        ("P2", "P1"),
    ])

    coloring = {
        "P1": 0,
        "P2": 1,
    }

    structures = solve_coloring_instance_with_witness(
        g, set(), coloring, 2, 2, 2
    )

    assert structures is not None
    assert len(structures) == 1
    assert structures[0].structure_type == "cycle"

    assert validate_solution(
        g, set(), structures, 2, 2, 2
    )


def test_reconstruct_multiple_disjoint_cycles():

    g = nx.DiGraph()

    for p in ["P1", "P2", "P3", "P4"]:
        g.add_node(p, node_type="pair")

    g.add_edges_from([
        ("P1", "P2"),
        ("P2", "P1"),
        ("P3", "P4"),
        ("P4", "P3"),
    ])

    coloring = {
        "P1": 0,
        "P2": 1,
        "P3": 2,
        "P4": 3,
    }

    structures = solve_coloring_instance_with_witness(
        g, set(), coloring, 4, 2, 2
    )

    assert structures is not None
    assert len(structures) == 2

    assert all(
        structure.structure_type == "cycle"
        for structure in structures
    )

    assert validate_solution(
        g, set(), structures, 4, 2, 2
    )


def test_infeasible_instance_returns_none():

    g = nx.DiGraph()

    g.add_node("P1", node_type="pair")

    coloring = {
        "P1": 0,
    }

    structures = solve_coloring_instance_with_witness(
        g, set(), coloring, 2, 2, 2
    )

    assert structures is None


def test_decision_and_witness_solvers_agree():

    for seed in range(30):

        rng = random.Random(seed)

        g = nx.DiGraph()

        pair_count = rng.randint(3, 7)
        donor_count = rng.randint(1, 2)

        donors = {
            f"A{i}" for i in range(donor_count)
        }

        pairs = {
            f"P{i}" for i in range(pair_count)
        }

        g.add_nodes_from(donors, node_type="altruistic")
        g.add_nodes_from(pairs, node_type="pair")

        nodes = list(g.nodes)

        # Generate valid directed kidney-exchange graphs.
        for u in nodes:
            for v in nodes:

                # No self-loops.
                if u == v:
                    continue

                # Altruistic donors cannot receive incoming edges.
                if v in donors:
                    continue

                if rng.random() < 0.30:
                    g.add_edge(u, v)

        target = rng.randint(2, 3)

        coloring = {
            node: rng.randrange(3 * target)
            for node in nodes
        }

        max_cycle_length = 2
        max_path_length = 2

        # Run the original decision algorithm.
        decision = solve_coloring_instance(
            g,
            donors,
            coloring,
            target,
            max_cycle_length,
            max_path_length,
        )

        # Run the witness reconstruction algorithm.
        structures = solve_coloring_instance_with_witness(
            g,
            donors,
            coloring,
            target,
            max_cycle_length,
            max_path_length,
        )

        # Both algorithms must agree.
        assert decision == (structures is not None), (
            f"Mismatch for seed {seed}"
        )

        # Every reconstructed solution must be valid.
        if structures is not None:

            assert validate_solution(
                g,
                donors,
                structures,
                target,
                max_cycle_length,
                max_path_length,
            )
