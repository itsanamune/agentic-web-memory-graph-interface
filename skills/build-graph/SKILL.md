---
name: build-graph
description: "Wire up navigation between crawled pages — adds bidirectional links (links_to/links_from) so Claude can traverse the memory graph. Run after crawling to connect pages. Also makes the output usable as an Obsidian vault. Triggers on: build graph, connect pages, add links, add backlinks, or as the next step after crawling."
---

# Knowledge Graph Builder

Transform a folder of crawled markdown pages into a **navigable knowledge graph** — the agent-native equivalent of a website's link structure. Each page gets `links_to` (outgoing) and `links_from` (incoming) metadata in its YAML frontmatter, and body links are rewritten from absolute URLs to relative markdown paths.

**Why this matters:** Without graph links, crawled pages are isolated documents. With them, Claude can navigate related content the same way it navigates a codebase — following connections from one file to the next through structured metadata. This enables multi-hop reasoning ("what topics are related to this one?") and gated discovery (read the index, grep frontmatter, follow only relevant links).

The output doubles as an **Obsidian vault** — humans can visualize and browse the same graph that Claude traverses programmatically.

## When to Use

- **After crawling** a website with the `crawl` skill (this is the natural next step)
- When the user wants to **connect pages** with navigation links
- When the user says "build graph", "add links", "add backlinks", or "connect pages"
- When the user wants to make crawled content **traversable** rather than just searchable

## Prerequisites

- Crawled pages in `output/pages/` with a `registry.json` (produced by the `crawl` skill)
- Python 3.10+ with `pyyaml`

## Supporting Documentation

**Read these files from the skill directory before writing the graph builder:**

- [docs/graph-algorithm.md](docs/graph-algorithm.md) -- **CRITICAL**: The complete two-pass algorithm specification. Read this first. It defines the exact algorithm, frontmatter schema, relative path computation, link detection rules, and edge cases.
- [docs/obsidian/](docs/obsidian/) -- Obsidian vault format documentation for compatibility:
  - [docs/obsidian/Internal links.md](docs/obsidian/Internal%20links.md) -- How Obsidian handles internal links
  - [docs/obsidian/Properties.md](docs/obsidian/Properties.md) -- YAML frontmatter properties format
  - [docs/obsidian/Backlinks.md](docs/obsidian/Backlinks.md) -- How Obsidian displays backlinks
  - [docs/obsidian/Graph view.md](docs/obsidian/Graph%20view.md) -- Graph visualization requirements
  - [docs/obsidian/Tags.md](docs/obsidian/Tags.md), [docs/obsidian/Aliases.md](docs/obsidian/Aliases.md) -- Additional metadata formats
- [examples/build_graph.py](examples/build_graph.py) -- **Reference implementation** -- read for the full pattern
- [examples/_shared.py](examples/_shared.py) -- Shared utilities (URL normalization, registry, frontmatter helpers)

## Workflow

### Step 1: Locate the Crawled Data

Find the output directory. Look for:

- `./output/registry.json` (default location)
- Ask the user if not found at the default path

Read the registry to understand:
- How many pages were crawled
- What domain(s) are present
- What the silo structure looks like

### Step 2: Write the Graph Builder Script

Read [docs/graph-algorithm.md](docs/graph-algorithm.md) for the complete two-pass algorithm specification -- this is the authoritative reference for what the script must do.

**Use a subagent** (Task tool) to write a custom Python graph builder script. Give the subagent:

- The `registry.json` path and pages directory path
- The base URL (from registry data)
- The `${CLAUDE_SKILL_DIR}/docs/graph-algorithm.md` path to read for the algorithm
- The `${CLAUDE_SKILL_DIR}/examples/build_graph.py` path to read for implementation patterns

### The Two-Pass Algorithm

The script implements the algorithm defined in [docs/graph-algorithm.md](docs/graph-algorithm.md):

**Pass 1 -- Scan and Build Link Maps:**
1. Walk every `.md` file in the pages directory
2. Parse YAML frontmatter to get `canonical_url` and `title`
3. Find all markdown links `[text](url)` in the body using regex
4. For each internal link that exists in the registry, record as outgoing
5. Build two maps:
   - `outgoing[filepath]` = list of normalized target URLs
   - `backlinks[url]` = list of `{source_file, source_title}` dicts

**Pass 2 -- Update Files with Graph Metadata:**
1. For each `.md` file:
   - Compute `links_to`: list of relative `.md` paths to outgoing targets
   - Compute `links_from`: list of `{title, path}` dicts for incoming links
   - Update YAML frontmatter with `links_to` and `links_from`
   - Rewrite absolute internal URLs in body to relative `.md` paths
   - Add LLM navigation comment if not already present
   - Save the file

### Key Requirements

- **Relative paths only**: Use `os.path.relpath()` to compute paths between files. Prefix with `./` when not starting with `../`. Always use forward slashes.
- **No self-references**: Never add a page as its own `link_to` or `link_from`.
- **Deduplication**: A page may link to the same target multiple times in the body -- record it only once in `links_to`.
- **Valid YAML**: Frontmatter must be parseable by Obsidian and standard YAML parsers.
- **Internal link detection**: Same domain = internal. Skip `mailto:`, `tel:`, `javascript:`, fragment-only (`#anchor`), and external domains.

### Step 3: Run the Script

```bash
python3 {output_dir}/build_graph_script.py
```

Save the script in the output directory alongside the crawl script.

### Step 4: Report Results

After the graph is built, report:

- Files processed
- Total outgoing links found
- Total backlink connections created
- Average links per page
- Most-linked pages (top 5-10 by incoming link count)
- Orphan pages (no incoming links)
- Suggest running the `generate-index` skill next

## Frontmatter After Graph Building

```yaml
---
title: "How to Use Widgets"
canonical_url: https://example.com/docs/widgets
description: "A guide to widget configuration"
crawled_at: "2026-04-17T12:00:00+00:00"
links_to:
  - ./advanced-widgets.md
  - ../api/widget-api.md
links_from:
  - title: "Getting Started"
    path: ../getting-started.md
  - title: "Widget API Reference"
    path: ../api/widget-api.md
---
```

- `links_to` -- relative paths to pages this page links to (outgoing edges)
- `links_from` -- `{title, path}` dicts for pages that link here (incoming edges)

## LLM Navigation Comment

Added to the top of each page's body (after the frontmatter closing `---`):

```html
<!-- LLM NAVIGATION: This page is part of a knowledge graph.
See frontmatter for links_to (outgoing) and links_from (incoming) connections.
Use relative paths to traverse the graph. -->
```

This comment tells LLMs how to navigate the graph when they encounter these files.

## Obsidian Compatibility

The output is designed to double as an Obsidian vault:

- YAML frontmatter follows Obsidian's [Properties](docs/obsidian/Properties.md) format
- Relative markdown links work in Obsidian's preview and edit modes
- The graph view plugin can visualize the link structure (see [Graph view](docs/obsidian/Graph%20view.md))
- Obsidian's backlinks pane shows the `links_from` connections (see [Backlinks](docs/obsidian/Backlinks.md))

To use as a vault, open the `output/` folder directly in Obsidian.
