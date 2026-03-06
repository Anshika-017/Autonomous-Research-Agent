"""
Playwright Browser Automation + BeautifulSoup HTML Scraper
Handles JS-rendered pages, extracts clean structured text
"""
import asyncio
from typing import Optional, Dict
from playwright.async_api import async_playwright, Browser, BrowserContext
from bs4 import BeautifulSoup
import re


SKIP_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".mp4", ".mp3")
TIMEOUT_MS = 15_000

class PlaywrightScraper:
    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
        )
        self._context = await self._browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )

    async def stop(self):
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def scrape(self, url: str) -> Optional[Dict]:
        """Scrape a URL and return structured content."""
        if any(url.lower().endswith(ext) for ext in SKIP_EXTENSIONS):
            return None
        if not self._context:
            return None

        page = None
        try:
            page = await self._context.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            await asyncio.sleep(1.5)  # let JS settle

            html = await page.content()
            title = await page.title()

            text = self._extract_text(html)
            metadata = self._extract_metadata(html)

            return {
                "url": url,
                "title": title,
                "text": text,
                "metadata": metadata,
                "char_count": len(text),
            }
        except Exception as e:
            print(f"[Playwright] Failed to scrape {url}: {e}")
            return None
        finally:
            if page:
                await page.close()

    def _extract_text(self, html: str) -> str:
        """BeautifulSoup clean text extraction."""
        soup = BeautifulSoup(html, "lxml")

        # Remove noise elements
        for tag in soup(["script", "style", "nav", "footer", "header",
                          "aside", "ads", "iframe", "noscript", "form"]):
            tag.decompose()

        # Prioritize article/main content
        main = (
            soup.find("article")
            or soup.find("main")
            or soup.find(id=re.compile(r"content|main|article", re.I))
            or soup.find(class_=re.compile(r"content|article|post|body", re.I))
            or soup.body
        )

        if not main:
            return ""

        # Get clean text
        text = main.get_text(separator="\n", strip=True)
        # Collapse whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return text.strip()

    def _extract_metadata(self, html: str) -> Dict:
        """Extract Open Graph and meta tags."""
        soup = BeautifulSoup(html, "lxml")
        meta = {}
        for tag in soup.find_all("meta"):
            name = tag.get("property") or tag.get("name") or ""
            content = tag.get("content", "")
            if name and content:
                meta[name] = content[:300]
        return meta
