"""
Tavily Search Tool — deep web search with AI-optimized results
"""
import os
from typing import List, Dict
from tavily import TavilyClient
from tenacity import retry, stop_after_attempt, wait_exponential


class TavilySearchTool:
    def __init__(self):
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            raise ValueError("TAVILY_API_KEY not set in environment")
        self.client = TavilyClient(api_key=api_key)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=5))
    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Run a Tavily search. Returns list of:
        {"title", "url", "content", "score", "published_date"}
        """
        try:
            response = self.client.search(
                query=query,
                search_depth="advanced",   # deep search
                max_results=max_results,
                include_answer=False,
                include_raw_content=False,
            )
            results = response.get("results", [])
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "score": r.get("score", 0),
                    "published_date": r.get("published_date", ""),
                }
                for r in results
            ]
        except Exception as e:
            print(f"[Tavily] Search failed for '{query}': {e}")
            return []
