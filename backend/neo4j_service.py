"""Multilingual term retrieval framework.

Copyright (c) 2026 Yifan Feng
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import logging
import os
from typing import Any

try:
    from neo4j import GraphDatabase
    from neo4j.graph import Node, Relationship
except ImportError:  # pragma: no cover - allows the main query path to keep working.
    GraphDatabase = None
    Node = Any
    Relationship = Any

_logger = logging.getLogger("term.neo4j")
_driver = None

DISPLAY_KEYS = (
    "concept_label",
    "name",
    "term",
    "zh_term",
    "label",
    "title",
    "meaning",
)


# ===============================
# 获取或初始化 Neo4j 驱动
# ===============================
def _get_driver():
    if GraphDatabase is None:
        raise RuntimeError("neo4j package is not installed")

    global _driver
    if _driver is None:
        uri = os.getenv("NEO4J_URI", "").strip()
        if not uri:
            raise RuntimeError("NEO4J_URI is not set")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "")
        _driver = GraphDatabase.driver(uri, auth=(user, password))
    return _driver


# ===============================
# 提取 Neo4j 节点显示名称
# ===============================
def _node_name(node: Node) -> str:
    for key in DISPLAY_KEYS:
        value = node.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    labels = list(node.labels)
    return labels[0] if labels else node.element_id


# ===============================
# 转换 Neo4j 节点为前端图谱格式
# ===============================
def _node_payload(node: Node, *, is_center: bool = False) -> dict[str, Any]:
    labels = list(node.labels)
    return {
        "id": node.element_id,
        "name": _node_name(node),
        "label": labels[0] if labels else "Node",
        "labels": labels,
        "properties": dict(node.items()),
        "isCenter": is_center,
    }


# ===============================
# 转换 Neo4j 关系为前端图谱格式
# ===============================
def _edge_payload(rel: Relationship, source_id: str, target_id: str) -> dict[str, Any]:
    return {
        "id": rel.element_id,
        "source": source_id,
        "target": target_id,
        "type": rel.type,
        "properties": dict(rel.items()),
    }


# ===============================
# 查询术语的一跳知识图谱
# ===============================
def get_term_graph(concept_label: str | None, limit: int = 36) -> dict[str, Any]:
    """Return a one-hop graph around the Neo4j Concept node matching MySQL concept.concept_label."""
    if not concept_label:
        return {"nodes": [], "edges": []}
    if not os.getenv("NEO4J_URI", "").strip():
        return {"nodes": [], "edges": []}

    limit = max(1, min(int(limit), 80))
    database = os.getenv("NEO4J_DATABASE", "neo4j")
    cypher = """
    MATCH (c:Concept {label: $concept_label})
    OPTIONAL MATCH (c)-[r]-(n)
    RETURN c, r, n
    LIMIT $limit
    """

    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    try:
        with _get_driver().session(database=database) as session:
            records = session.run(
                cypher,
                concept_label=concept_label,
                limit=limit,
            )
            for record in records:
                center = record["c"]
                rel = record["r"]
                neighbor = record["n"]

                nodes[center.element_id] = _node_payload(center, is_center=True)
                if neighbor is None or rel is None:
                    continue

                nodes[neighbor.element_id] = _node_payload(neighbor)
                edges.append(_edge_payload(rel, center.element_id, neighbor.element_id))
    except Exception as exc:
        _logger.warning("neo4j graph query failed for %r: %s", concept_label, exc)
        return {"nodes": [], "edges": [], "error": "knowledge_graph_unavailable"}

    return {"nodes": list(nodes.values()), "edges": edges}
