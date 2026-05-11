# Web Search & Browsing Specification — Phase 4/6

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09  
> **Gap Reference:** GAP-1 from gap-analysis.md

---

## 1. Overview

Web search is a core capability described in the README (§البحث والويب). The companion can search the web, summarize results, extract information from pages, and enforce safe-search policies for child users.

---

## 2. Architecture

```
User asks a question requiring web info
    │
    ├──► [1] Intent Detection: needs web search?
    │    └── LLM decides: answerable from memory vs. needs fresh data
    │
    ├──► [2] Query Generation
    │    └── LLM transforms user question into optimal search query
    │
    ├──► [3] Search Provider
    │    ├── Primary: SearXNG (self-hosted, private)
    │    ├── Fallback: DuckDuckGo API (no tracking)
    │    └── Optional: Google Custom Search (API key)
    │
    ├──► [4] Result Processing
    │    ├── Fetch top 5 URLs
    │    ├── Extract text content (trafilatura / BeautifulSoup)
    │    └── Chunk and rank by relevance
    │
    ├──► [5] LLM Synthesis
    │    ├── Summarize findings
    │    ├── Cite sources with URLs
    │    └── Answer user's original question
    │
    └──► [6] Safe Search Filter (if child user)
         ├── Enable safe search parameter on provider
         ├── Filter results against blocked domains
         └── Post-filter: LLM checks result safety
```

---

## 3. Search Provider Strategy

```python
class SearchProvider(ABC):
    @abstractmethod
    async def search(self, query: str, num_results: int = 5, safe_search: bool = False) -> list[SearchResult]:
        pass

class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source: str           # Provider name

class DuckDuckGoProvider(SearchProvider):
    async def search(self, query: str, num_results: int = 5, safe_search: bool = False) -> list[SearchResult]:
        from duckduckgo_search import DDGS
        ddgs = DDGS()
        results = ddgs.text(query, max_results=num_results, safesearch="on" if safe_search else "off")
        return [SearchResult(
            title=r["title"], url=r["href"], snippet=r["body"], source="duckduckgo"
        ) for r in results]

class SearXNGProvider(SearchProvider):
    def __init__(self, base_url: str = "http://localhost:8888"):
        self.base_url = base_url
    
    async def search(self, query: str, num_results: int = 5, safe_search: bool = False) -> list[SearchResult]:
        async with aiohttp.ClientSession() as session:
            resp = await session.get(f"{self.base_url}/search", params={
                "q": query, "format": "json",
                "safesearch": "2" if safe_search else "0",
            })
            data = await resp.json()
            return [SearchResult(
                title=r["title"], url=r["url"], snippet=r.get("content", ""), source="searxng"
            ) for r in data.get("results", [])[:num_results]]
```

---

## 4. Page Content Extraction

```python
import trafilatura

class WebContentExtractor:
    async def extract(self, url: str, max_chars: int = 5000) -> str:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return ""
        text = trafilatura.extract(downloaded, include_links=False, include_tables=True)
        return (text or "")[:max_chars]
```

---

## 5. Safe Search for Child Users

```python
BLOCKED_DOMAINS = [
    "reddit.com", "4chan.org", "twitter.com",
    # Configurable by guardian in permissions
]

async def filtered_search(query: str, user: User) -> list[SearchResult]:
    safe_search = user.role == UserRole.CHILD
    
    results = await search_provider.search(query, safe_search=safe_search)
    
    if user.role == UserRole.CHILD:
        # Filter blocked domains
        results = [r for r in results if not any(d in r.url for d in BLOCKED_DOMAINS)]
        
        # LLM safety check on snippets
        safe_results = []
        for r in results:
            classification = await classify_content(r.snippet, user.age_group)
            if classification.category == "safe":
                safe_results.append(r)
        results = safe_results
    
    return results
```

---

## 6. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/search` | Execute web search |
| POST | `/api/search/extract` | Extract content from URL |
| GET | `/api/search/providers` | List available providers |

---

## 7. Integration with Chat

The LLM Router can invoke web search as a tool:

```python
WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current information",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
            },
            "required": ["query"]
        }
    }
}
```

---

## 8. Configuration

```bash
# Web Search
SEARCH_ENABLED=true
SEARCH_PROVIDER=duckduckgo          # duckduckgo / searxng / google
SEARXNG_URL=http://localhost:8888
GOOGLE_SEARCH_API_KEY=
GOOGLE_SEARCH_CX=
SEARCH_MAX_RESULTS=5
SEARCH_CONTENT_MAX_CHARS=5000
SEARCH_SAFE_DOMAINS_BLOCKLIST=      # Comma-separated
```

---

## 9. Dependencies

```
duckduckgo-search
trafilatura
beautifulsoup4
```
