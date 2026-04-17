"""
Website crawler CLI — discovers and scrapes pages via Firecrawl.

Usage:
    python crawl.py https://example.com/blog \\
        --output-dir ./output \\
        --max-pages 100 \\
        --include "/blog/*" \\
        --exclude "/blog/tag/*" \\
        --firecrawl-url http://localhost:3002 \\
        --api-key fc-xxx \\
        --timeout 30 \\
        --resume

Flow:
    1. Health-check the Firecrawl server
    2. Discover URLs via /v1/map
    3. Filter by include/exclude globs and max-pages limit
    4. Resume from checkpoint if --resume is set
    5. Scrape each URL (with retry) → save as .md with YAML frontmatter
    6. Register in output/registry.json
    7. Checkpoint every 10 pages; SIGINT saves state gracefully
    8. Print summary
"""

import argparse
import asyncio
import json
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

from _shared import (
    FirecrawlClient,
    FirecrawlError,
    URLRegistry,
    normalize_url,
    rebuild_file,
    should_include,
    url_to_filepath,
)

# ---------------------------------------------------------------------------
# Checkpoint helpers
# ---------------------------------------------------------------------------

CHECKPOINT_FILENAME = ".crawl_checkpoint.json"


def save_checkpoint(output_dir: Path, completed: list[str], pending: list[str]) -> None:
    """Persist crawl progress so we can resume later."""
    cp = {"completed": completed, "pending": pending}
    (output_dir / CHECKPOINT_FILENAME).write_text(json.dumps(cp, indent=2))


def load_checkpoint(output_dir: Path) -> tuple[list[str], list[str]] | None:
    """Load a previous checkpoint.  Returns (completed, pending) or None."""
    cp_path = output_dir / CHECKPOINT_FILENAME
    if not cp_path.exists():
        return None
    data = json.loads(cp_path.read_text())
    return data["completed"], data["pending"]


# ---------------------------------------------------------------------------
# Core crawl logic
# ---------------------------------------------------------------------------

async def crawl(args: argparse.Namespace) -> None:
    base_url = args.base_url.rstrip("/")
    output_dir = Path(args.output_dir)
    pages_dir = output_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    registry = URLRegistry(output_dir / "registry.json", base_url)
    client = FirecrawlClient(
        base_url=args.firecrawl_url,
        api_key=args.api_key,
        timeout=args.timeout,
    )

    # -- Graceful shutdown on SIGINT --
    shutdown_requested = False
    completed_urls: list[str] = []

    def handle_sigint(sig, frame):
        nonlocal shutdown_requested
        shutdown_requested = True
        print("\n[!] SIGINT received — saving checkpoint and exiting...")

    signal.signal(signal.SIGINT, handle_sigint)

    try:
        # 1. Health check
        print(f"[*] Checking Firecrawl at {args.firecrawl_url} ...")
        if not await client.health_check():
            print("[!] Firecrawl is not reachable. Exiting.")
            sys.exit(1)
        print("[+] Firecrawl is healthy.")

        # 2. Discover or resume
        pending_urls: list[str] = []

        if args.resume:
            checkpoint = load_checkpoint(output_dir)
            if checkpoint:
                completed_urls, pending_urls = checkpoint
                print(f"[*] Resuming: {len(completed_urls)} done, {len(pending_urls)} remaining.")

        if not pending_urls:
            print(f"[*] Discovering URLs from {base_url} ...")
            raw_urls = await client.map_urls(base_url)
            print(f"    Found {len(raw_urls)} raw URLs.")

            # 3. Filter
            filtered = [
                normalize_url(u, base_url)
                for u in raw_urls
                if should_include(u, base_url, args.include, args.exclude)
            ]
            # Deduplicate while preserving order
            seen: set[str] = set()
            unique: list[str] = []
            for u in filtered:
                if u not in seen:
                    seen.add(u)
                    unique.append(u)
            filtered = unique

            print(f"    After filtering: {len(filtered)} URLs.")

            # 4. Limit
            if args.max_pages and len(filtered) > args.max_pages:
                filtered = filtered[: args.max_pages]
                print(f"    Capped to {args.max_pages} pages.")

            pending_urls = filtered

        # 5. Scrape loop
        total = len(pending_urls) + len(completed_urls)
        errors: list[tuple[str, str]] = []

        for i, url in enumerate(list(pending_urls), start=len(completed_urls) + 1):
            if shutdown_requested:
                break

            print(f"[{i}/{total}] Scraping {url}")

            # Retry up to 3 times
            result: dict | None = None
            for attempt in range(1, 4):
                try:
                    result = await client.scrape(url)
                    break
                except FirecrawlError as exc:
                    print(f"    Attempt {attempt}/3 failed: {exc}")
                    if attempt < 3:
                        await asyncio.sleep(2 ** attempt)

            if result is None:
                errors.append((url, "all retries exhausted"))
                pending_urls.remove(url)
                continue

            # Build frontmatter
            metadata = result.get("metadata", {})
            fm = {
                "title": metadata.get("title", ""),
                "canonical_url": url,
                "description": metadata.get("description", ""),
                "crawled_at": datetime.now(timezone.utc).isoformat(),
            }
            body = result.get("markdown", "")
            content = rebuild_file(fm, body)

            # Save file
            rel_path = url_to_filepath(url, base_url)
            file_path = pages_dir / rel_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content)

            # Register
            registry.register(url, f"pages/{rel_path}", title=fm["title"])

            completed_urls.append(url)
            pending_urls.remove(url)

            # Checkpoint every 10 pages
            if len(completed_urls) % 10 == 0:
                save_checkpoint(output_dir, completed_urls, pending_urls)

        # Final checkpoint
        save_checkpoint(output_dir, completed_urls, pending_urls)

        # 6. Summary
        print("\n" + "=" * 60)
        print(f"  Crawl complete: {len(completed_urls)}/{total} pages scraped")
        print(f"  Registry:       {registry.count()} entries")
        print(f"  Output:         {pages_dir.resolve()}")
        if errors:
            print(f"  Errors:         {len(errors)}")
            for url, reason in errors:
                print(f"    - {url}: {reason}")
        if pending_urls:
            print(f"  Remaining:      {len(pending_urls)} (use --resume to continue)")
        print("=" * 60)

    finally:
        await client.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crawl a website via Firecrawl and save pages as markdown.",
    )
    parser.add_argument("base_url", help="Root URL to crawl (e.g. https://example.com/blog)")
    parser.add_argument("--output-dir", default="./output", help="Output directory (default: ./output)")
    parser.add_argument("--max-pages", type=int, default=100, help="Max pages to crawl (default: 100)")
    parser.add_argument("--include", action="append", default=[], help="URL path glob to include (repeatable)")
    parser.add_argument("--exclude", action="append", default=[], help="URL path glob to exclude (repeatable)")
    parser.add_argument("--firecrawl-url", default="http://localhost:3002", help="Firecrawl server URL")
    parser.add_argument("--api-key", default="", help="Firecrawl API key")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP request timeout in seconds")
    parser.add_argument("--resume", action="store_true", help="Resume from last checkpoint")

    args = parser.parse_args()
    asyncio.run(crawl(args))


if __name__ == "__main__":
    main()
