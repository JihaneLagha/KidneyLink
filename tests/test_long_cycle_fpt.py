import networkx as nx
import pytest

from kidneylink.long_cycle_fpt import (
    find_long_directed_cycle,
    reconstruct_long_directed_cycle,
)


def test_finds_cycle_between_k_and_2k():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "A"),
    ])

    assert find_long_directed_cycle(g, 3, 100, 100, 42)


def test_finds_cycle_longer_than_2k():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "D"),
        ("D", "E"),
        ("E", "A"),
    ])

    assert find_long_directed_cycle(g, 2, 100, 1000, 42)


def test_reconstructs_short_directed_cycle():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "A"),
    ])

    cycle = reconstruct_long_directed_cycle(
        g, 3, 100, 100, 42
    )

    assert cycle is not None
    assert len(cycle) == 3
    assert len(set(cycle)) == 3

    assert all(
        g.has_edge(cycle[i], cycle[(i + 1) % len(cycle)])
        for i in range(len(cycle))
    )


def test_reconstructs_long_directed_cycle():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "D"),
        ("D", "E"),
        ("E", "A"),
    ])

    cycle = reconstruct_long_directed_cycle(
        g, 2, 100, 1000, 42
    )

    assert cycle is not None
    assert len(cycle) >= 2
    assert len(set(cycle)) == len(cycle)

    assert all(
        g.has_edge(cycle[i], cycle[(i + 1) % len(cycle)])
        for i in range(len(cycle))
    )


def test_rejects_directed_acyclic_graph():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "D"),
        ("D", "E"),
    ])

    assert not find_long_directed_cycle(g, 3, 100, 100, 42)


def test_rejects_cycle_shorter_than_k():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "A"),
        ("B", "C"),
    ])

    assert not find_long_directed_cycle(g, 3, 100, 100, 42)


def test_rejects_insufficient_vertices():
    g = nx.DiGraph()
    g.add_edge("A", "B")

    assert not find_long_directed_cycle(g, 3)


def test_invalid_k():
    g = nx.DiGraph()

    with pytest.raises(ValueError):
        find_long_directed_cycle(g, 1)


def test_invalid_path_repetitions():
    g = nx.DiGraph()

    with pytest.raises(ValueError):
        find_long_directed_cycle(g, 2, path_repetitions=0)


def test_invalid_partition_repetitions():
    g = nx.DiGraph()

    with pytest.raises(ValueError):
        find_long_directed_cycle(
            g, 2, partition_repetitions=0
        )


def test_invalid_graph_type():
    with pytest.raises(TypeError):
        reconstruct_long_directed_cycle(
            nx.Graph(), 2
        )


def test_rejects_cycle_above_maximum_length():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "D"),
        ("D", "E"),
        ("E", "A"),
    ])

    result = find_long_directed_cycle(
        g,
        3,
        path_repetitions=100,
        partition_repetitions=100,
        seed=42,
        max_cycle_length=4,
    )

    assert not result


def test_accepts_cycle_at_maximum_length():
    g = nx.DiGraph()
    g.add_edges_from([
        ("A", "B"),
        ("B", "C"),
        ("C", "A"),
    ])

    assert find_long_directed_cycle(
        g,
        3,
        path_repetitions=100,
        seed=42,
        max_cycle_length=3,
    )


def test_rejects_maximum_smaller_than_minimum():
    g = nx.DiGraph()
    g.add_edge("A", "B")

    with pytest.raises(ValueError):
        find_long_directed_cycle(
            g,
            3,
            max_cycle_length=2,
        )
