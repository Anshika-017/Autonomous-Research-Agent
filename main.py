"""
OpenClaw FastAPI Backend
WebSocket streaming + REST endpoints
"""
import asyncio
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from agents.orchestrator import OpenClawOrchestrator

app = FastAPI(title="OpenClaw API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResearchRequest(BaseModel):
    name: str
    depth: Optional[str] = "deep"   # "fast" | "deep"


@app.get("/health")
async def health():
    return {"status": "ok", "version": "3.0.0"}


@app.websocket("/ws/research")
async def research_ws(websocket: WebSocket):
    """
    WebSocket endpoint — streams live agent events to frontend.
    Client sends: {"name": "Jensen Huang"}
    Server sends: stream of JSON event objects
    """
    await websocket.accept()
    try:
        raw = await websocket.receive_text()
        data = json.loads(raw)
        name = data.get("name", "").strip()
        depth = data.get("depth", "deep")

        if not name:
            await websocket.send_json({"type": "error", "message": "Name is required"})
            return

        orchestrator = OpenClawOrchestrator()

        async def emit(event: dict):
            await websocket.send_json(event)

        await orchestrator.run(name=name, depth=depth, emit=emit)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass


@app.get("/api/graph/{name}")
async def get_graph(name: str):
    """Return Neo4j graph data for a researched person."""
    from graph.neo4j_client import Neo4jClient
    client = Neo4jClient()
    data = await client.get_entity_graph(name)
    client.close()
    return data


@app.delete("/api/graph/{name}")
async def delete_graph(name: str):
    """Delete a person's graph data."""
    from graph.neo4j_client import Neo4jClient
    client = Neo4jClient()
    await client.delete_entity(name)
    client.close()
    return {"deleted": True}
