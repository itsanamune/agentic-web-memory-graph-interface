"""
Shared utilities for the web memory graph pipeline.

Provides URL normalization, filepath mapping, URL filtering, a JSON-backed
URL registry, an async Firecrawl client, and frontmatter parsing helpers.
"""

import json
import re
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

import httpx
import yaml


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

def normalize_url(url: str, base_domain: str) -> str:
    """Normalize a URL for consistent comparison and storage.

    - Resolves relative paths against *base_domain*
    - Forces https scheme
    - Lowercases the hostname
    - Strips query string, fragment, and trailing slash
    """
    # If base_domain looks like a full URL, extract just the origin
    if "://" in base_domain:
        base_origin = base_domain.rstrip("/")
    else:
        base_origin = f"https://{base_domain.rstrip('/')}"

    # Resolve relative URLs
    if not url.startswith(("http://", "https://")):
        url = urljoin(base_origin + "/", url)

    parsed = urlparse(url)

    # Force https, lowercase host, drop query/fragment
    normalized = urlunparse((
        "https",
        parsed.hostname or "",
        parsed.path.rstrip("/") or "/",
        "",  # params
        "",  # query
        "",  # fragment
    ))
    return normalized


def url_to_filepath(url: str, base_url: str) -> str:
    """Convert a URL to a relative .md filepath with the domain as top folder.

    Examples:
        url_to_filepath("https://example.com/blog/post", "https://example.com")
        → "example.com/blog/post.md"

        url_to_filepath("https://example.com", "https://example.com")
        → "example.com/index.md"

        url_to_filepath("https://example.com/", "https://example.com")
        → "example.com/index.md"
    """
    parsed = urlparse(normalize_url(url, base_url))
    domain = parsed.hostname or ""
    path = parsed.path.strip("/")

    if not path:
        return f"{domain}/index.md"

    return f"{domain}/{path}.md"


def should_include(
    url: str,
    base_url: str,
    includes: list[str] | None = None,
    excludes: list[str] | None = None,
) -> bool:
    """Decide whether *url* should be crawled.

    1. Must share the same domain as *base_url*.
    2. If *includes* patterns are given, the path must match at least one.
    3. If *excludes* patterns are given, the path must not match any.
    """
    base_parsed = urlparse(base_url if "://" in base_url else f"https://{base_url}")
    url_parsed = urlparse(url if "://" in url else f"https://{url}")

    # Domain gate
    if (url_parsed.hostname or "").lower() != (base_parsed.hostname or "").lower():
        return False

    path = url_parsed.path or "/"

    # Include filter (whitelist)
    if includes:
        if not any(fnmatch(path, pat) for pat in includes):
            return False

    # Exclude filter (blacklist)
    if excludes:
        if any(fnmatch(path, pat) for pat in excludes):
            return False

    return True


# ---------------------------------------------------------------------------
# URL Registry — JSON-backed crawl state
# ---------------------------------------------------------------------------

class URLRegistry:
    """Persistent registry mapping normalized URLs to filepaths and metadata.

    Stored as JSON: ``{normalized_url: {filepath, title, crawled_at}}``.
    """

    def __init__(self, path: str | Path, base_domain: str) -> None:
        self.path = Path(path)
        # Auto-detect if base_domain is a full URL
        if "://" in base_domain:
            self.base_domain = urlparse(base_domain).hostname or base_domain
        else:
            self.base_domain = base_domain.lower().strip("/")

        self._data: dict[str, dict] = {}
        if self.path.exists():
            self._data = json.loads(self.path.read_text())

    # -- Mutations --

    def register(
        self,
        url: str,
        filepath: str,
        title: str = "",
        crawled_at: str | None = None,
    ) -> None:
        """Add or update an entry."""
        key = normalize_url(url, self.base_domain)
        self._data[key] = {
            "filepath": filepath,
            "title": title,
            "crawled_at": crawled_at or datetime.now(timezone.utc).isoformat(),
        }
        self._save()

    # -- Queries --

    def lookup(self, url: str) -> dict | None:
        """Return the entry dict for *url*, or None."""
        return self._data.get(normalize_url(url, self.base_domain))

    def contains(self, url: str) -> bool:
        return normalize_url(url, self.base_domain) in self._data

    def all_entries(self) -> dict[str, dict]:
        """Return a shallow copy of the full registry."""
        return dict(self._data)

    def count(self) -> int:
        return len(self._data)

    def entries_by_section(self) -> dict[str, list[dict]]:
        """Group entries by silo (second path segment; first is domain).

        For ``example.com/blog/post.md`` the section is ``blog``.
        Pages at the domain root fall under ``_root``.
        """
        sections: dict[str, list[dict]] = {}
        for url, entry in self._data.items():
            parts = entry["filepath"].split("/")
            # parts[0] = domain, parts[1] = section (if exists)
            section = parts[1] if len(parts) > 2 else "_root"
            sections.setdefault(section, []).append({**entry, "url": url})
        return sections

    # -- Internal --

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data, indent=2))


# ---------------------------------------------------------------------------
# Firecrawl async client
# ---------------------------------------------------------------------------

class FirecrawlError(Exception):
    """Raised when the Firecrawl API returns an error."""


class FirecrawlClient:
    """Lightweight async client for Firecrawl v1 REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:3002",
        api_key: str = "",
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
        )

    async def health_check(self) -> bool:
        """Return True if the Firecrawl server is reachable."""
        try:
            resp = await self._client.get("/")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def map_urls(self, url: str) -> list[str]:
        """Discover URLs on a site via the /v1/map endpoint."""
        resp = await self._client.post("/v1/map", json={"url": url})
        if resp.status_code != 200:
            raise FirecrawlError(f"map failed ({resp.status_code}): {resp.text}")
        data = resp.json()
        if not data.get("success"):
            raise FirecrawlError(f"map returned failure: {data}")
        return data.get("links", [])

    async def scrape(
        self,
        url: str,
        formats: list[str] | None = None,
    ) -> dict:
        """Scrape a single URL.  Returns the full result dict.

        *formats* defaults to ``["markdown"]`` — set to ``["markdown", "html"]``
        if you also need the raw HTML.
        """
        payload: dict = {
            "url": url,
            "formats": formats or ["markdown"],
        }
        resp = await self._client.post("/v1/scrape", json=payload)
        if resp.status_code != 200:
            raise FirecrawlError(f"scrape failed ({resp.status_code}): {resp.text}")
        data = resp.json()
        if not data.get("success"):
            raise FirecrawlError(f"scrape returned failure: {data}")
        return data.get("data", {})

    async def close(self) -> None:
        await self._client.aclose()


# ---------------------------------------------------------------------------
# Frontmatter helpers
# ---------------------------------------------------------------------------

_FM_FENCE = re.compile(r"^---\s*\n", re.MULTILINE)


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Split a markdown file into (frontmatter_dict, body).

    Returns an empty dict if no YAML front matter is found.
    """
    if not content.startswith("---"):
        return {}, content

    matches = list(_FM_FENCE.finditer(content))
    if len(matches) < 2:
        return {}, content

    fm_start = matches[0].end()
    fm_end = matches[1].start()
    fm_raw = content[fm_start:fm_end]
    body = content[matches[1].end():]

    try:
        fm = yaml.safe_load(fm_raw) or {}
    except yaml.YAMLError:
        fm = {}

    return fm, body


def rebuild_file(fm_dict: dict, body: str) -> str:
    """Reassemble a markdown file from frontmatter dict and body text."""
    if not fm_dict:
        return body

    fm_yaml = yaml.dump(fm_dict, default_flow_style=False, sort_keys=False)
    return f"---\n{fm_yaml}---\n{body}"
