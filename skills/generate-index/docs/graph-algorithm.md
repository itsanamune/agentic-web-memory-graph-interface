# Knowledge Graph Algorithm Reference

This document describes the two-pass algorithm for building a bidirectional knowledge graph from a directory of markdown files. Claude should read this before writing a graph-building script for any site.

## Concepts

### What is a knowledge graph in this context?
A collection of markdown files where each file knows:
- **links_to** — what other pages it links to (outgoing)
- **links_from** — what other pages link back to it (incoming)

This is stored in YAML frontmatter, enabling graph traversal without a database.

### Frontmatter schema

```yaml
---
title: "Page Title"
canonical_url: https://example.com/original/url
description: "Meta description"
crawled_at: "2026-04-17T12:00:00+00:00"
links_to:
  - ./sibling-page.md
  - ../other-section/page.md
links_from:
  - title: "Referring Page Title"
    path: ./referring-page.md
  - title: "Another Referrer"
    path: ../section/another.md
---
```

### Why relative paths?
- The graph works locally without hosting
- Files can be moved together and links still work
- Tools like Obsidian can follow them directly

## Algorithm: Two-Pass Link Analysis

### Pass 1: Scan and build link maps

```
For each .md file in the pages directory:
    1. Read the file
    2. Parse YAML frontmatter to get canonical_url and title
    3. Find all markdown links [text](url) in the body using regex
    4. For each link:
        a. Skip non-internal links (different domain, mailto:, #anchor-only, etc.)
        b. Strip URL fragment (#section)
        c. Normalize the URL (lowercase domain, strip trailing slash, force https)
        d. Check if this URL exists in our registry (was it crawled?)
        e. If yes: record it as an outgoing link from this file
    5. Build two maps:
        - outgoing[this_file] = [list of normalized target URLs]
        - backlinks[target_url] = [{source_file, source_title}, ...]
```

### Pass 2: Update files with graph metadata

```
For each .md file in the pages directory:
    1. Parse frontmatter and body
    2. Get this file's canonical_url from frontmatter

    3. Build links_to array:
        - For each outgoing URL from Pass 1:
        - Look up its filepath in the registry
        - Compute relative path from this file to the target
        - Use os.path.relpath(target, this_file_dir)
        - Normalize to forward slashes
        - Prefix with ./ if not starting with ../

    4. Build links_from array:
        - Look up this file's canonical_url in the backlinks map
        - For each source that links here:
        - Compute relative path from this file to the source
        - Include {title, path} dict

    5. Update frontmatter:
        - Set links_to if non-empty
        - Set links_from if non-empty
        - Remove links_to/links_from if empty (clean up stale data)

    6. Rewrite body links:
        - Replace absolute internal URLs with relative .md paths
        - https://example.com/blog/post -> ./post.md (if in same dir)
        - Preserve link text: [Click Here](./post.md)

    7. Add LLM navigation comment at top of body if not present:
        <!-- LLM NAVIGATION: This page is part of a knowledge graph.
        See frontmatter for links_to (outgoing) and links_from (incoming).
        Use relative paths to traverse the graph. -->

    8. Save the file
```

### Key implementation details

**Regex for markdown links:**
```python
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
```

**Internal link detection:**
A link is internal if:
- It has the same domain as the base URL, OR
- It's a relative path (no scheme, no netloc)

Skip these:
- `#anchor` (fragment-only)
- `mailto:` links
- `tel:` links
- `javascript:` links
- External domains

**Relative path computation:**
```python
import os
target_abs = pages_dir / target_filepath
from_dir = current_file.parent
rel = os.path.relpath(target_abs, from_dir)
rel = rel.replace("\\", "/")  # Windows compat
if not rel.startswith("../"):
    rel = f"./{rel}"
```

**Self-reference filtering:**
Never add a page as its own link_to or link_from.

**Deduplication:**
A page may link to the same target multiple times in the body — only record it once in links_to.

## Index Generation

After building the graph, generate two index files:

### llms.txt
Machine-readable index following the llms.txt convention:
```
# Site Name - Knowledge Graph
> Crawled and graph-linked content from domain.com

## Section Name
- [Page Title](pages/domain.com/section/page.md): Page Title

## Another Section
- [Page Title](pages/domain.com/another/page.md): Page Title
```

Group pages by their first URL path segment (the "silo"). Sort alphabetically.

### index.md
Human-readable landing page with total count, section breakdown, and resource links.

## File Organization

Output directory structure mirrors the URL tree:
```
output/
├── llms.txt
├── index.md
├── registry.json
└── pages/
    └── example.com/           <- domain is top-level folder
        ├── index.md           <- root page
        ├── blog/              <- URL silo
        │   ├── first-post.md
        │   └── second-post.md
        └── docs/              <- another silo
            ├── intro.md
            └── api/
                └── reference.md
```

The domain folder ensures multiple sites can coexist in the same output directory.

## Registry Format

The registry maps normalized URLs to filepaths:
```json
{
  "https://example.com/blog/first-post": {
    "filepath": "example.com/blog/first-post.md",
    "title": "First Post",
    "crawled_at": "2026-04-17T12:00:00+00:00"
  }
}
```

Used by the graph builder to resolve internal links — if a URL isn't in the registry, it wasn't crawled, so we can't link to it.
