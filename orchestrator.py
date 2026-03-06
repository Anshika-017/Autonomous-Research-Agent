"""
OpenClaw LangGraph Orchestrator
State machine agent: Search → Scrape → RAG → Graph → Synthesize
"""
import asyncio
from typing import TypedDict, Annotated, List, Dict, Any, Optional, Callable
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from tools.tavily_search import TavilySearchTool
from tools.playwright_scraper import PlaywrightScraper
from rag.pipeline import RAGPipeline
from graph.neo4j_client import Neo4jClient


# ── Agent State ───────────────────────────────────────────────────────────────

class ResearchState(TypedDict):
    name: str
    depth: str
    emit: Any                        # async callback to frontend
    search_results: List[Dict]
    scraped_pages: List[Dict]
    rag_chunks: List[str]
    graph_entities: List[Dict]
    synthesis: Optional[Dict]
    error: Optional[str]
    step: int


# ── Node implementations ──────────────────────────────────────────────────────

async def node_search(state: ResearchState) -> ResearchState:
    """Tavily deep search — multiple targeted queries."""
    await state["emit"]({"type": "step", "node": "search", "message": f"🔍 Searching for {state['name']}..."})

    tool = TavilySearchTool()
    queries = [
        f"{state['name']} founder CEO background education",
        f"{state['name']} company startup founding story",
        f"{state['name']} interviews philosophy leadership",
        f"{state['name']} news achievements 2023 2024",
        f"{state['name']} controversies criticism",
    ]
    if state["depth"] == "fast":
        queries = queries[:2]

    all_results = []
    for q in queries:
        await state["emit"]({"type": "query", "text": q})
        results = await tool.search(q, max_results=4)
        all_results.extend(results)
        await asyncio.sleep(0.3)

    # Deduplicate by URL
    seen_urls = set()
    unique = []
    for r in all_results:
        if r.get("url") not in seen_urls:
            seen_urls.add(r.get("url"))
            unique.append(r)

    await state["emit"]({"type": "found", "message": f"Found {len(unique)} unique sources"})
    return {**state, "search_results": unique, "step": state["step"] + 1}


async def node_scrape(state: ResearchState) -> ResearchState:
    """Playwright + BeautifulSoup — scrape top N pages for full content."""
    await state["emit"]({"type": "step", "node": "scrape", "message": "🌐 Scraping pages with Playwright..."})

    urls = [r["url"] for r in state["search_results"][:8]]  # top 8 URLs
    scraper = PlaywrightScraper()
    scraped = []

    try:
        await scraper.start()
        for url in urls:
            await state["emit"]({"type": "scrape", "url": url})
            page_data = await scraper.scrape(url)
            if page_data:
                scraped.append(page_data)
    finally:
        await scraper.stop()

    await state["emit"]({"type": "found", "message": f"Scraped {len(scraped)} pages successfully"})
    return {**state, "scraped_pages": scraped, "step": state["step"] + 1}


async def node_rag(state: ResearchState) -> ResearchState:
    """Embed all content into ChromaDB, then retrieve relevant chunks."""
    await state["emit"]({"type": "step", "node": "rag", "message": "🧠 Embedding content into ChromaDB..."})

    pipeline = RAGPipeline(collection_name=f"openclaw_{state['name'].replace(' ', '_').lower()}")

    # Combine search snippets + scraped content
    docs = []
    for r in state["search_results"]:
        if r.get("content"):
            docs.append({"text": r["content"], "source": r.get("url", ""), "type": "search"})
    for p in state["scraped_pages"]:
        if p.get("text"):
            docs.append({"text": p["text"][:4000], "source": p.get("url", ""), "type": "scraped"})

    await state["emit"]({"type": "found", "message": f"Embedding {len(docs)} documents..."})
    await pipeline.add_documents(docs)

    # Retrieve most relevant chunks for key topics
    queries = [
        f"{state['name']} background career history",
        f"{state['name']} company product vision",
        f"{state['name']} philosophy quotes beliefs",
    ]
    chunks = []
    for q in queries:
        results = await pipeline.query(q, n_results=5)
        chunks.extend(results)

    await state["emit"]({"type": "found", "message": f"Retrieved {len(chunks)} relevant chunks from RAG"})
    return {**state, "rag_chunks": chunks, "step": state["step"] + 1}


async def node_graph(state: ResearchState) -> ResearchState:
    """Extract entities and relationships → store in Neo4j."""
    await state["emit"]({"type": "step", "node": "graph", "message": "🕸 Building Neo4j knowledge graph..."})

    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # Use GPT-4o to extract entities from chunks
    sample_text = "\n".join(state["rag_chunks"][:10])
    response = await llm.ainvoke([
        SystemMessage(content="""Extract entities and relationships from this text about a person.
Return ONLY valid JSON:
{
  "person": {"name": "", "title": "", "nationality": ""},
  "companies": [{"name": "", "role": "", "founded_year": "", "status": "current|past"}],
  "education": [{"institution": "", "degree": "", "year": ""}],
  "relationships": [{"from": "", "to": "", "type": "WORKED_AT|FOUNDED|STUDIED_AT|INVESTED_IN|KNOWS"}],
  "topics": ["string"]
}"""),
        HumanMessage(content=f"Person: {state['name']}\n\nText:\n{sample_text[:3000]}")
    ])

    try:
        import json, re
        raw = response.content.strip()
        clean = re.sub(r"```json|```", "", raw).strip()
        entities = json.loads(clean)
    except Exception:
        entities = {"person": {"name": state["name"]}, "companies": [], "education": [], "relationships": [], "topics": []}

    # Store in Neo4j
    client = Neo4jClient()
    try:
        await client.upsert_person(entities)
        await state["emit"]({"type": "graph", "message": f"Graph updated: {len(entities.get('companies', []))} companies, {len(entities.get('relationships', []))} relationships"})
    finally:
        client.close()

    return {**state, "graph_entities": [entities], "step": state["step"] + 1}


async def node_synthesize(state: ResearchState) -> ResearchState:
    """GPT-4o final synthesis using all gathered evidence."""
    await state["emit"]({"type": "step", "node": "synthesize", "message": "🤖 GPT-4o synthesizing final profile..."})

    llm = ChatOpenAI(model="gpt-4o", temperature=0.2)

    context = "\n\n---\n\n".join(state["rag_chunks"][:15])
    graph_data = state["graph_entities"][0] if state["graph_entities"] else {}

    response = await llm.ainvoke([
        SystemMessage(content="""You are an elite research analyst. Synthesize all evidence into a comprehensive founder profile.
Return ONLY valid JSON matching this schema exactly:
{
  "name": string,
  "headline": string,
  "summary": string (3-4 sentences),
  "education": [string],
  "career_timeline": [{"year": string, "event": string}],
  "companies": [{"name": string, "role": string, "status": "current|past"}],
  "philosophy": [string],
  "notable_achievements": [string],
  "controversies": [string],
  "notable_quotes": [string],
  "sources": [{"title": string, "url": string, "snippet": string}],
  "traits": {
    "Vision": number (0-100),
    "Execution": number (0-100),
    "Innovation": number (0-100),
    "Leadership": number (0-100),
    "Resilience": number (0-100),
    "Influence": number (0-100)
  },
  "confidence_score": number (0-100)
}"""),
        HumanMessage(content=f"""Research target: {state['name']}

Graph entities: {str(graph_data)[:1000]}

Research context:
{context[:6000]}

Sources:
{str([{"url": r.get("url"), "title": r.get("title")} for r in state["search_results"][:10]])[:1000]}
""")
    ])

    import json, re
    raw = response.content.strip()
    clean = re.sub(r"```json|```", "", raw).strip()
    profile = json.loads(clean)

    # Enrich sources from actual search results
    profile["sources"] = [
        {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")[:200]}
        for r in state["search_results"][:12]
        if r.get("url")
    ]

    await state["emit"]({"type": "done", "profile": profile})
    return {**state, "synthesis": profile, "step": state["step"] + 1}


def should_scrape(state: ResearchState) -> str:
    """Skip scraping on fast mode if few results."""
    if state["depth"] == "fast" and len(state["search_results"]) < 3:
        return "rag"
    return "scrape"


# ── Build the Graph ───────────────────────────────────────────────────────────

def build_graph():
    g = StateGraph(ResearchState)
    g.add_node("search", node_search)
    g.add_node("scrape", node_scrape)
    g.add_node("rag", node_rag)
    g.add_node("graph", node_graph)
    g.add_node("synthesize", node_synthesize)

    g.set_entry_point("search")
    g.add_conditional_edges("search", should_scrape, {"scrape": "scrape", "rag": "rag"})
    g.add_edge("scrape", "rag")
    g.add_edge("rag", "graph")
    g.add_edge("graph", "synthesize")
    g.add_edge("synthesize", END)

    return g.compile()


# ── Orchestrator class ────────────────────────────────────────────────────────

class OpenClawOrchestrator:
    def __init__(self):
        self.graph = build_graph()

    async def run(self, name: str, depth: str, emit: Callable):
        await emit({"type": "start", "name": name})
        initial_state: ResearchState = {
            "name": name,
            "depth": depth,
            "emit": emit,
            "search_results": [],
            "scraped_pages": [],
            "rag_chunks": [],
            "graph_entities": [],
            "synthesis": None,
            "error": None,
            "step": 0,
        }
        try:
            await self.graph.ainvoke(initial_state)
        except Exception as e:
            await emit({"type": "error", "message": str(e)})
            raise
