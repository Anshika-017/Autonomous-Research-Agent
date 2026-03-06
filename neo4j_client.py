"""
Neo4j Knowledge Graph Client
Stores entities (Person, Company, University) and relationships
"""
import os
import asyncio
from typing import Dict, List, Any, Optional
from neo4j import AsyncGraphDatabase, AsyncDriver


class Neo4jClient:
    def __init__(self):
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "openclaw123")
        self._driver: AsyncDriver = AsyncGraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        asyncio.create_task(self._driver.close())

    async def upsert_person(self, data: Dict) -> None:
        """Create/update a Person node and all related nodes/relationships."""
        person = data.get("person", {})
        companies = data.get("companies", [])
        education = data.get("education", [])
        relationships = data.get("relationships", [])
        topics = data.get("topics", [])

        async with self._driver.session() as session:
            # Upsert Person
            await session.run(
                """
                MERGE (p:Person {name: $name})
                SET p.title = $title,
                    p.nationality = $nationality,
                    p.updated_at = datetime()
                """,
                name=person.get("name", "Unknown"),
                title=person.get("title", ""),
                nationality=person.get("nationality", ""),
            )

            # Upsert Companies + relationships
            for company in companies:
                await session.run(
                    """
                    MERGE (c:Company {name: $name})
                    SET c.status = $status
                    WITH c
                    MATCH (p:Person {name: $person_name})
                    MERGE (p)-[r:WORKED_AT]->(c)
                    SET r.role = $role,
                        r.founded_year = $founded_year,
                        r.status = $status
                    """,
                    name=company.get("name", ""),
                    person_name=person.get("name", "Unknown"),
                    role=company.get("role", ""),
                    founded_year=company.get("founded_year", ""),
                    status=company.get("status", "past"),
                )

            # Upsert Education
            for edu in education:
                await session.run(
                    """
                    MERGE (u:University {name: $name})
                    WITH u
                    MATCH (p:Person {name: $person_name})
                    MERGE (p)-[r:STUDIED_AT]->(u)
                    SET r.degree = $degree, r.year = $year
                    """,
                    name=edu.get("institution", ""),
                    person_name=person.get("name", "Unknown"),
                    degree=edu.get("degree", ""),
                    year=edu.get("year", ""),
                )

            # Upsert topics as Tag nodes
            for topic in topics:
                await session.run(
                    """
                    MERGE (t:Topic {name: $topic})
                    WITH t
                    MATCH (p:Person {name: $person_name})
                    MERGE (p)-[:ASSOCIATED_WITH]->(t)
                    """,
                    topic=topic,
                    person_name=person.get("name", "Unknown"),
                )

    async def get_entity_graph(self, name: str) -> Dict:
        """Return graph data for visualisation."""
        async with self._driver.session() as session:
            result = await session.run(
                """
                MATCH (p:Person {name: $name})-[r]->(n)
                RETURN p, r, n, type(r) as rel_type, labels(n) as node_labels
                LIMIT 50
                """,
                name=name,
            )
            nodes = []
            edges = []
            node_ids = set()

            async for record in result:
                p = record["p"]
                n = record["n"]
                r = record["r"]

                # Person node
                if p.element_id not in node_ids:
                    nodes.append({"id": p.element_id, "label": p["name"], "type": "Person"})
                    node_ids.add(p.element_id)

                # Related node
                if n.element_id not in node_ids:
                    nodes.append({
                        "id": n.element_id,
                        "label": n.get("name", ""),
                        "type": record["node_labels"][0] if record["node_labels"] else "Unknown",
                    })
                    node_ids.add(n.element_id)

                edges.append({
                    "from": p.element_id,
                    "to": n.element_id,
                    "label": record["rel_type"],
                })

            return {"nodes": nodes, "edges": edges}

    async def delete_entity(self, name: str) -> None:
        async with self._driver.session() as session:
            await session.run(
                "MATCH (p:Person {name: $name}) DETACH DELETE p",
                name=name,
            )
