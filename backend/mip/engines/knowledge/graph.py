"""Knowledge Graph Engine — Neo4j-backed graph with domain ontology."""
from __future__ import annotations

import uuid
from typing import Any, Optional

import structlog
from neo4j import AsyncGraphDatabase, AsyncDriver

from mip.core.config import settings

log = structlog.get_logger(__name__)

_driver: Optional[AsyncDriver] = None


async def get_driver() -> AsyncDriver:
    global _driver
    if _driver is None:
        _driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
    return _driver


async def close_driver() -> None:
    global _driver
    if _driver:
        await _driver.close()
        _driver = None


# ---------- Node creation helpers ----------

async def upsert_person(person_id: str, name: str, org_id: Optional[str] = None) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (p:Person {id: $id})
            SET p.name = $name, p.org_id = $org_id
            """,
            id=person_id, name=name, org_id=org_id,
        )


async def upsert_meeting(meeting_id: str, title: str, meeting_type: str, start_time: str) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (m:Meeting {id: $id})
            SET m.title = $title, m.type = $type, m.start_time = $start_time
            """,
            id=meeting_id, title=title, type=meeting_type, start_time=start_time,
        )


async def link_attended(person_id: str, meeting_id: str, role: Optional[str] = None) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MATCH (p:Person {id: $pid}), (m:Meeting {id: $mid})
            MERGE (p)-[r:ATTENDED]->(m)
            SET r.role = $role
            """,
            pid=person_id, mid=meeting_id, role=role,
        )


async def upsert_topic(topic_id: str, name: str) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            "MERGE (t:Topic {id: $id}) SET t.name = $name",
            id=topic_id, name=name,
        )


async def link_discussed(meeting_id: str, topic_id: str) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MATCH (m:Meeting {id: $mid}), (t:Topic {id: $tid})
            MERGE (m)-[:DISCUSSED]->(t)
            """,
            mid=meeting_id, tid=topic_id,
        )


async def upsert_task(task_id: str, description: str, meeting_id: str, owner_id: Optional[str] = None) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (task:Task {id: $id})
            SET task.description = $description
            WITH task
            MATCH (m:Meeting {id: $mid})
            MERGE (m)-[:GENERATED]->(task)
            """,
            id=task_id, description=description, mid=meeting_id,
        )
        if owner_id:
            await session.run(
                """
                MATCH (p:Person {id: $pid}), (task:Task {id: $tid})
                MERGE (p)-[:OWNS]->(task)
                """,
                pid=owner_id, tid=task_id,
            )


async def upsert_decision(decision_id: str, text: str, meeting_id: str) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (d:Decision {id: $id})
            SET d.text = $text
            WITH d
            MATCH (m:Meeting {id: $mid})
            MERGE (m)-[:DECIDED]->(d)
            """,
            id=decision_id, text=text, mid=meeting_id,
        )


async def upsert_organization(org_id: str, name: str) -> None:
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            "MERGE (o:Organization {id: $id}) SET o.name = $name",
            id=org_id, name=name,
        )


async def query_meeting_graph(meeting_id: str) -> list[dict[str, Any]]:
    """Return all nodes and relationships connected to a meeting."""
    driver = await get_driver()
    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (m:Meeting {id: $mid})-[r]-(n)
            RETURN m, r, n, type(r) as rel_type, labels(n) as node_labels
            """,
            mid=meeting_id,
        )
        records = await result.data()
        return records


async def build_meeting_knowledge_graph(
    meeting_id: str,
    title: str,
    meeting_type: str,
    start_time: str,
    speakers: list[dict],
    topics: list[str],
    decisions: list[str],
    tasks: list[dict],
) -> None:
    """Full graph construction for a completed meeting."""
    await upsert_meeting(meeting_id, title, meeting_type, start_time)

    for sp in speakers:
        await upsert_person(sp["id"], sp.get("name", "Unknown"), sp.get("org_id"))
        await link_attended(sp["id"], meeting_id, sp.get("role"))

    for i, topic in enumerate(topics):
        topic_id = f"{meeting_id}:topic:{i}"
        await upsert_topic(topic_id, topic)
        await link_discussed(meeting_id, topic_id)

    for i, dec in enumerate(decisions):
        dec_id = f"{meeting_id}:decision:{i}"
        await upsert_decision(dec_id, dec, meeting_id)

    for t in tasks:
        await upsert_task(t["id"], t["description"], meeting_id, t.get("owner_id"))

    log.info("knowledge_graph.built", meeting_id=meeting_id)
