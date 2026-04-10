"""
AICS Actor Graph Service — NetworkX-based actor relationship builder.

Tracks co-occurrence of actors across events and builds a weighted
undirected graph for relationship analysis.
"""

import networkx as nx
from typing import Optional

_graph: nx.Graph = nx.Graph()

# Known actor capability scores (extendable via data files)
ACTOR_CAPABILITIES: dict[str, float] = {
    "russia": 0.95,
    "united states": 0.95,
    "china": 0.90,
    "nato": 0.92,
    "ukraine": 0.65,
    "israel": 0.85,
    "iran": 0.70,
    "hamas": 0.45,
    "hezbollah": 0.50,
    "north korea": 0.55,
    "turkey": 0.70,
    "india": 0.75,
    "pakistan": 0.65,
}


def add_event_actors(event_id: str, actors: list[str]) -> None:
    """
    Add actors from an event to the graph.
    Creates edges between all co-occurring actors, weighted by frequency.
    """
    normalized = [a.strip().lower() for a in actors if a.strip()]
    for actor in normalized:
        if not _graph.has_node(actor):
            _graph.add_node(actor, event_count=0)
        _graph.nodes[actor]["event_count"] += 1

    # Create/strengthen edges between all actor pairs in this event
    for i in range(len(normalized)):
        for j in range(i + 1, len(normalized)):
            a, b = normalized[i], normalized[j]
            if _graph.has_edge(a, b):
                _graph[a][b]["weight"] += 1
                _graph[a][b]["events"].append(event_id)
            else:
                _graph.add_edge(a, b, weight=1, events=[event_id])


def get_actor_capability(actor: str) -> float:
    """Return the capability score for an actor, default 0.5."""
    return ACTOR_CAPABILITIES.get(actor.strip().lower(), 0.5)


def get_avg_actor_capability(actors: list[str]) -> float:
    """Return the average capability score across a list of actors."""
    if not actors:
        return 0.5
    scores = [get_actor_capability(a) for a in actors]
    return sum(scores) / len(scores)


def get_related_actors(actor: str, top_n: int = 5) -> list[dict]:
    """Return the top-N actors most connected to the given actor."""
    actor = actor.strip().lower()
    if actor not in _graph:
        return []

    neighbors = []
    for neighbor in _graph.neighbors(actor):
        edge = _graph[actor][neighbor]
        neighbors.append({
            "actor": neighbor,
            "co_occurrences": edge["weight"],
            "capability": get_actor_capability(neighbor),
        })

    neighbors.sort(key=lambda x: x["co_occurrences"], reverse=True)
    return neighbors[:top_n]


def get_graph_summary() -> dict:
    """Return a summary of the actor graph."""
    return {
        "total_actors": _graph.number_of_nodes(),
        "total_relationships": _graph.number_of_edges(),
        "top_actors": sorted(
            [
                {"actor": n, "event_count": d.get("event_count", 0)}
                for n, d in _graph.nodes(data=True)
            ],
            key=lambda x: x["event_count"],
            reverse=True,
        )[:10],
    }


def reset():
    """Reset the graph — useful for testing."""
    global _graph
    _graph = nx.Graph()
