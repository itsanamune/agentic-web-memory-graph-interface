"""
Two-pass graph builder — adds bidirectional links to crawled markdown pages.

Usage:
    python build_graph.py \\
        --pages-dir ./output/pages \\
        --registry ./output/registry.json \\
        --base-url https://example.com

Pass 1 — Scan:
    Walk every .md file under --pages-dir, extract internal markdown links,
    and build forward (outgoing) and reverse (backlink) maps.

Pass 2 — Rewrite:
    Update each file's YAML frontmatter with:
      - links_to:   list of relative .md paths this page links to
      - links_from: list of {title, path} dicts for pages linking here
    Rewrite body links from absolute URLs to relative .md paths.
    Append an LLM navigation comment at the end of each file.
"""

import argparse
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from _shared import (
    URLRegistry,
    normalize_url,
    parse_frontmatter,
    rebuild_file,
    url_to_filepath,
)

# Matches markdown links: [text](url)
_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")


# ---------------------------------------------------------------------------
# Pass 1 — Scan for links
# ---------------------------------------------------------------------------

def scan_links(
    pages_dir: Path,
    registry: URLRegistry,
    base_url: str,
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Walk .md files and build outgoing + backlink maps.

    Returns:
        (outgoing, backlinks) where each maps a normalized URL to a set of
        normalized URLs.
    """
    outgoing: dict[str, set[str]] = {}
    backlinks: dict[str, set[str]] = {}

    base_domain = urlparse(base_url).hostname or base_url

    for md_file in pages_dir.rglob("*.md"):
        content = md_file.read_text()
        fm, body = parse_frontmatter(content)
        source_url = fm.get("canonical_url", "")
        if not source_url:
            continue

        source_norm = normalize_url(source_url, base_url)
        outgoing.setdefault(source_norm, set())

        for _text, href in _MD_LINK_RE.findall(body):
            # Skip anchors, mailto, external
            if href.startswith(("#", "mailto:")):
                continue

            # Resolve relative hrefs
            if not href.startswith(("http://", "https://")):
                href = f"{base_url.rstrip('/')}/{href.lstrip('/')}"

            target_parsed = urlparse(href)
            target_domain = (target_parsed.hostname or "").lower()

            # Only internal links
            if target_domain != base_domain:
                continue

            target_norm = normalize_url(href, base_url)

            # Skip self-references
            if target_norm == source_norm:
                continue

            # Only track links to pages we actually crawled
            if not registry.contains(target_norm):
                continue

            outgoing[source_norm].add(target_norm)
            backlinks.setdefault(target_norm, set()).add(source_norm)

    return outgoing, backlinks


# ---------------------------------------------------------------------------
# Pass 2 — Rewrite files
# ---------------------------------------------------------------------------

def rewrite_files(
    pages_dir: Path,
    registry: URLRegistry,
    base_url: str,
    outgoing: dict[str, set[str]],
    backlinks: dict[str, set[str]],
) -> int:
    """Update frontmatter and body links in every .md file.

    Returns the number of files updated.
    """
    updated = 0

    for md_file in pages_dir.rglob("*.md"):
        content = md_file.read_text()
        fm, body = parse_frontmatter(content)
        source_url = fm.get("canonical_url", "")
        if not source_url:
            continue

        source_norm = normalize_url(source_url, base_url)

        # -- Build links_to (relative paths) --
        links_to: list[str] = []
        for target_url in sorted(outgoing.get(source_norm, [])):
            entry = registry.lookup(target_url)
            if entry:
                target_abs = pages_dir / entry["filepath"].removeprefix("pages/")
                rel = os.path.relpath(target_abs, md_file.parent)
                # Normalize to forward slashes
                rel = rel.replace("\\", "/")
                links_to.append(rel)

        # -- Build links_from (title + relative path) --
        links_from: list[dict[str, str]] = []
        for source_back_url in sorted(backlinks.get(source_norm, [])):
            entry = registry.lookup(source_back_url)
            if entry:
                back_abs = pages_dir / entry["filepath"].removeprefix("pages/")
                rel = os.path.relpath(back_abs, md_file.parent)
                rel = rel.replace("\\", "/")
                links_from.append({
                    "title": entry.get("title", ""),
                    "path": rel,
                })

        # Deduplicate
        links_to = sorted(set(links_to))
        seen_from: set[str] = set()
        deduped_from: list[dict[str, str]] = []
        for lf in links_from:
            if lf["path"] not in seen_from:
                seen_from.add(lf["path"])
                deduped_from.append(lf)
        links_from = deduped_from

        # -- Update frontmatter --
        fm["links_to"] = links_to
        fm["links_from"] = links_from

        # -- Rewrite body links to relative .md paths --
        def replace_link(match: re.Match) -> str:
            text = match.group(1)
            href = match.group(2)

            # Skip non-http links
            if href.startswith(("#", "mailto:")):
                return match.group(0)

            # Resolve relative href
            if not href.startswith(("http://", "https://")):
                href = f"{base_url.rstrip('/')}/{href.lstrip('/')}"

            href_norm = normalize_url(href, base_url)
            entry = registry.lookup(href_norm)
            if not entry:
                return match.group(0)  # External or unknown — leave as-is

            target_abs = pages_dir / entry["filepath"].removeprefix("pages/")
            rel = os.path.relpath(target_abs, md_file.parent).replace("\\", "/")
            return f"[{text}]({rel})"

        body = _MD_LINK_RE.sub(replace_link, body)

        # -- LLM navigation comment --
        nav_lines = ["<!-- LLM Navigation"]
        if links_to:
            nav_lines.append("Related pages (outgoing):")
            for lt in links_to:
                nav_lines.append(f"  - {lt}")
        if links_from:
            nav_lines.append("Pages linking here:")
            for lf in links_from:
                nav_lines.append(f"  - {lf['title']}: {lf['path']}")
        nav_lines.append("-->")
        nav_comment = "\n".join(nav_lines)

        # Remove any existing LLM nav comment before appending new one
        body = re.sub(r"<!-- LLM Navigation.*?-->", "", body, flags=re.DOTALL).rstrip()
        body = body + "\n\n" + nav_comment + "\n"

        # -- Write back --
        md_file.write_text(rebuild_file(fm, body))
        updated += 1

    return updated


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a bidirectional link graph across crawled markdown pages.",
    )
    parser.add_argument("--pages-dir", default="./output/pages", help="Directory containing .md pages")
    parser.add_argument("--registry", default="./output/registry.json", help="Path to URL registry JSON")
    parser.add_argument("--base-url", required=True, help="Base URL of the crawled site")

    args = parser.parse_args()

    pages_dir = Path(args.pages_dir)
    if not pages_dir.exists():
        print(f"[!] Pages directory not found: {pages_dir}")
        return

    registry = URLRegistry(args.registry, args.base_url)
    if registry.count() == 0:
        print("[!] Registry is empty — run crawl.py first.")
        return

    print(f"[*] Scanning {pages_dir} for internal links...")
    outgoing, backlinks = scan_links(pages_dir, registry, args.base_url)

    total_out = sum(len(v) for v in outgoing.values())
    total_back = sum(len(v) for v in backlinks.values())
    print(f"    Found {total_out} outgoing links, {total_back} backlinks.")

    print("[*] Rewriting files with bidirectional graph data...")
    updated = rewrite_files(pages_dir, registry, args.base_url, outgoing, backlinks)

    print(f"\n[+] Done — {updated} files updated with graph navigation.")


if __name__ == "__main__":
    main()
