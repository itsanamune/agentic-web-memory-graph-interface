---
name: crawl
description: "Build a persistent memory of any website — crawl multiple pages and save them as a clean, navigable markdown wiki that Claude can traverse like a codebase. Use when the user wants to save a site for reference, deeply research a body of content, access JS-rendered pages Claude can't normally read, or build a knowledge base from a URL. Triggers on: crawl, scrape, save this site, memorize, download, or grab content from a website."
---

# Website Crawler

Crawl any public website and convert it into a lightweight markdown wiki — clean content with structured metadata, organized in a navigable directory tree. This is the first step in building a **memory graph**: a persistent, portable knowledge base that Claude can efficiently traverse using gated discovery (index → frontmatter → follow links) instead of expensive page-by-page web fetching.

**Why this matters:** WebFetch summarizes pages through a secondary LLM, losing ~21% of content and all navigation structure. Raw web pages are full of boilerplate HTML, CSS, and JavaScript noise. Memory graphs give Claude the full content with 90% fewer tokens and zero information loss — plus bidirectional links for multi-hop reasoning across pages.

## When to Use

- The user wants to **save a site or section of a site** as a persistent reference
- The user needs to work with **multiple pages** across a website, not just one
- The user needs to **read JS-rendered pages** that WebFetch or web search can't access
- The user is doing **competitive intelligence** or content analysis
- The user wants a **portable knowledge base** they can drop into any Claude Code session, skill, or project
- The user says "crawl", "scrape", "save this site", "download", "memorize", or "grab" a site

**When NOT to use:** For quick, single-page lookups or one-off factual questions, use web search or WebFetch instead. This skill is for building persistent, multi-page knowledge.

## Prerequisites

- Firecrawl must be running (use the `firecrawl-setup` skill if not)
- Python 3.10+ with `httpx` and `pyyaml`

## Supporting Documentation

Read these files from the skill directory before writing the crawl script:

- [docs/firecrawl-api.md](docs/firecrawl-api.md) -- Firecrawl API reference (endpoints, parameters, response formats)
- [docs/firecrawl-python-sdk.md](docs/firecrawl-python-sdk.md) -- Python SDK usage examples and patterns
- [examples/crawl.py](examples/crawl.py) -- **Reference crawler implementation** -- read this for the full pattern
- [examples/_shared.py](examples/_shared.py) -- Shared utilities (URL normalization, registry, frontmatter helpers)

## Workflow

### Step 1: Parse the Request

Extract from the user's message:

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `base_url` | Yes | -- | The website URL to crawl |
| `max_pages` | No | 100 | Maximum number of pages to scrape |
| `output_dir` | No | `./output` in cwd | Where to save output |
| `include` | No | -- | URL path globs to include (e.g., `/blog/*`) |
| `exclude` | No | -- | URL path globs to exclude (e.g., `/tag/*`) |

### Step 2: Verify Firecrawl

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3002
```

If Firecrawl is not running (non-200 response), tell the user to run the `firecrawl-setup` skill first.

### Step 3: Install Dependencies

```bash
pip install httpx pyyaml
```

### Step 4: Reconnaissance -- Map the Site

Before writing the crawl script, discover the site's structure using Firecrawl's `/v1/map` endpoint:

```bash
curl -s -X POST http://localhost:3002/v1/map \
    -H 'Content-Type: application/json' \
    -d '{"url": "BASE_URL_HERE", "limit": 100}' | python3 -c "
import json, sys
data = json.load(sys.stdin)
urls = data.get('links', [])
print(f'Found {len(urls)} URLs')
from urllib.parse import urlparse
from collections import Counter
segments = Counter()
for u in urls:
    parts = urlparse(u).path.strip('/').split('/')
    if parts and parts[0]:
        segments[parts[0]] += 1
print('URL segments (silos):')
for seg, count in segments.most_common(20):
    print(f'  /{seg}/ -- {count} pages')
"
```

Report the discovered site structure to the user and confirm scope before proceeding. This step prevents wasting time crawling irrelevant sections.

### Step 5: Write the Crawl Script

Read the reference implementation at [examples/crawl.py](examples/crawl.py) and shared utilities at [examples/_shared.py](examples/_shared.py) to understand the patterns.

**Use a subagent** (Task tool) to write a custom Python crawl script tailored to this specific website. Give the subagent:

- The `base_url` and parameters from Step 1
- The site structure discovered in Step 4
- The reference scripts to read (provide the `${CLAUDE_SKILL_DIR}` paths)
- Instructions to adapt the script to this site's topology

The script MUST:

1. Use Firecrawl's `/v1/map` for URL discovery
2. Use Firecrawl's `/v1/scrape` for page content (`formats: ["markdown"]`, `onlyMainContent: true`)
3. Filter URLs to stay within the target domain
4. Apply include/exclude glob patterns
5. Save pages to `{output_dir}/pages/{domain}/{path}.md` -- domain is the top-level folder, URL path segments create subdirectories
6. Add YAML frontmatter to each page (see Frontmatter Format below)
7. Maintain a registry at `{output_dir}/registry.json` mapping URLs to filepaths
8. Support checkpoint/resume via `{output_dir}/.crawl_checkpoint.json`
9. Handle errors gracefully with retry logic
10. Print clear progress output
11. Save checkpoint on Ctrl+C (SIGINT handler)

### Step 6: Run the Script

```bash
python3 {output_dir}/crawl_script.py
```

Save the script in the output directory so the user has it for re-runs.

### Step 7: Report Results

After crawling completes, report:

- Total pages crawled successfully
- Any errors or failed URLs
- Site structure discovered (silos and page counts per silo)
- Output directory location and total file size
- Suggest running the `build-graph` skill next to add bidirectional links

## Frontmatter Format

Each crawled page gets this YAML frontmatter:

```yaml
---
title: "Page Title From Metadata"
canonical_url: https://example.com/blog/my-post
description: "Meta description from the page"
crawled_at: "2026-04-17T12:00:00+00:00"
---
```

- `title` -- from the page's `<title>` tag or `og:title` meta
- `canonical_url` -- the original URL of the page
- `description` -- from `<meta name="description">` or `og:description`
- `crawled_at` -- ISO 8601 timestamp of when the page was scraped

## Output Structure

The output mirrors the URL tree with the domain as the top-level folder:

```
output/
├── registry.json
├── .crawl_checkpoint.json
├── crawl_script.py
└── pages/
    └── example.com/
        ├── index.md
        ├── blog/
        │   ├── first-post.md
        │   └── second-post.md
        └── docs/
            └── getting-started.md
```

## Adapting to Different Site Types

Every website has a different topology. The crawl script should be adapted based on what the reconnaissance step reveals:

| Site Type | Typical Structure | Recommended Excludes |
|-----------|-------------------|---------------------|
| Blog | Flat under `/blog/` | `/tag/*`, `/author/*`, `/page/*`, `/category/*` |
| Documentation | Deep nested tree | Usually crawl everything |
| E-commerce | Product catalogs | Search results, filters, pagination, `/cart/*` |
| Marketing | Mixed sections | Focus on specific sections the user cares about |
| Forum/Community | Threaded discussions | User profiles, search, login pages |

Use judgment about include/exclude patterns and confirm scope with the user before crawling.
