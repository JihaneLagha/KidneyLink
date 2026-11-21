from dataclasses import dataclass, field
from typing import Hashable, Set

import networkx as nx


@dataclass
class KidneyExchangeGraph:
    """Directed compatibility graph for kidney exchange."""

    graph: nx.DiGraph = field(default_factory=nx.DiGraph)
    altruistic_donors: Set[Hashable] = field(default_factory=set)

    def add_pair(self, pair_id: Hashable) -> None:
        """Add a patient-donor pair to the graph."""
        if pair_id is None or pair_id == "":
            raise ValueError("Pair ID cannot be empty.")
        if pair_id in self.graph:
            raise ValueError(f"Vertex already exists: {pair_id}")

        self.graph.add_node(pair_id, node_type="pair")

    def add_altruistic_donor(self, donor_id: Hashable) -> None:
        """Add an altruistic donor to the graph."""
        if donor_id is None or donor_id == "":
            raise ValueError("Donor ID cannot be empty.")
        if donor_id in self.graph:
            raise ValueError(f"Vertex already exists: {donor_id}")

        self.graph.add_node(donor_id, node_type="altruistic")
        self.altruistic_donors.add(donor_id)

    def add_compatibility(
        self,
        donor_vertex: Hashable,
        recipient_pair: Hashable,
    ) -> None:
        """Add a directed compatibility edge from donor to recipient pair."""
        if donor_vertex not in self.graph:
            raise ValueError(f"Unknown donor vertex: {donor_vertex}")

        if recipient_pair not in self.graph:
            raise ValueError(f"Unknown recipient pair: {recipient_pair}")

        if self.graph.nodes[recipient_pair].get("node_type") != "pair":
            raise ValueError("Recipients must be patient pairs.")

        if donor_vertex == recipient_pair:
            raise ValueError("Self-loops are not allowed.")

        self.graph.add_edge(donor_vertex, recipient_pair)

    def validate(self) -> bool:
        """Validate the kidney exchange compatibility graph."""

        if not self.altruistic_donors.issubset(self.graph.nodes):
            raise ValueError("An altruistic donor is missing from the graph.")

        # Every vertex must have a recognized type, and the donor set
        # must agree with the node metadata.
        for node, data in self.graph.nodes(data=True):
            node_type = data.get("node_type")

            if node_type not in ("pair", "altruistic"):
                raise ValueError(
                    f"Invalid or missing node_type for vertex: {node}"
                )

            if node_type == "altruistic":
                if node not in self.altruistic_donors:
                    raise ValueError(
                        f"Altruistic vertex {node} is missing "
                        "from altruistic_donors."
                    )
                if self.graph.in_degree(node) != 0:
                    raise ValueError(
                        f"Altruistic donor {node} must have no incoming edges."
                    )
            elif node in self.altruistic_donors:
                raise ValueError(
                    f"Patient-pair vertex {node} is incorrectly listed "
                    "as an altruistic donor."
                )

        if nx.number_of_selfloops(self.graph) > 0:
            raise ValueError("Self-loops are not allowed.")

        # Every compatibility edge must terminate at a patient pair.
        for donor_vertex, recipient_vertex in self.graph.edges:
            if self.graph.nodes[recipient_vertex].get("node_type") != "pair":
                raise ValueError(
                    f"Invalid compatibility edge: {donor_vertex} "
                    f"-> {recipient_vertex}. Recipients must be patient pairs."
                )

        return True

    @property
    def number_of_vertices(self) -> int:
        return self.graph.number_of_nodes()

    @property
    def number_of_edges(self) -> int:
        return self.graph.number_of_edges()

    @property
    def patient_pairs(self) -> Set[Hashable]:
        return {
            node
            for node, data in self.graph.nodes(data=True)
            if data.get("node_type") == "pair"
        }

    def summary(self) -> dict:
        return {
            "vertices": self.number_of_vertices,
            "compatibility_edges": self.number_of_edges,
            "patient_donor_pairs": len(self.patient_pairs),
            "altruistic_donors": len(self.altruistic_donors),
        }
