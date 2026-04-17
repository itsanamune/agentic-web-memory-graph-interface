---
name: generate-index
description: "Create the discovery entry point for a memory graph — generates llms.txt and index.md so Claude can navigate the content top-down. Final step after crawling and graph-building. Enables GitHub Pages deployment. Triggers on: generate index, create llms.txt, make discoverable, or as the last pipeline step."
---

# Index Generator

Generate the **entry point** for a memory graph — two index files that make the entire knowledge base discoverable. `llms.txt` follows the llms.txt convention for machine-readable content discovery, and `index.md` provides a human-readable landing page with overview and navigation.

**Why this matters:** Without an index, Claude has to scan every file to find relevant content. With `llms.txt` and `index.md`, Claude can start at the top and navigate down — the same gated discovery pattern as reading a codebase's README first. This is also what makes the graph deployable to GitHub Pages for consumption by any LLM.

## When to Use

- **After building the graph** with the `build-graph` skill (final pipeline step)
- When the user wants a **table of contents** or entry point for their crawled content
- When the user mentions **llms.txt** or wants LLM-friendly content discovery
- When the user wants to **deploy** the memory graph to GitHub Pages
- As the **final step** in the crawl → build-graph → generate-index pipeline

## Prerequisites

- Crawled pages with a `registry.json` (produced by the `crawl` skill)
- Ideally, graph metadata already added (by the `build-graph` skill)

## Supporting Documentation

Read these files from the skill directory:

- [docs/graph-algorithm.md](docs/graph-algorithm.md) -- Index format specification (see the "Index Generation" section for `llms.txt` and `index.md` formats)
- [examples/generate_index.py](examples/generate_index.py) -- **Reference implementation** -- read for the full pattern
- [examples/_shared.py](examples/_shared.py) -- Shared utilities

## Workflow

### Step 1: Locate the Registry

Find `./output/registry.json` or ask the user for the path.

Read the registry to understand:
- Total page count
- Domain(s) present
- Section/silo breakdown (first URL path segment groups)

### Step 2: Write the Index Generator Script

**Use a subagent** (Task tool) to write a custom Python script. Give the subagent:

- The `registry.json` path and output directory path
- The site name (from the user, or derive from the domain)
- The `${CLAUDE_SKILL_DIR}/examples/generate_index.py` path to read for patterns
- The `${CLAUDE_SKILL_DIR}/docs/graph-algorithm.md` path to read for the index format spec

The script must generate two files:

#### llms.txt Format

Machine-readable index following the llms.txt convention. Group pages by their first URL path segment (the "silo") and sort alphabetically:

```
# {Site Name} - Knowledge Graph

> Crawled and graph-linked content from {domain}

## {Section Name}

- [{Page Title}](pages/{domain}/{section}/{page}.md): {Page Title}

## {Another Section}

- [{Page Title}](pages/{domain}/{another}/{page}.md): {Page Title}
```

#### index.md Format

Human-readable landing page with overview, stats, and navigation:

```markdown
# {Site Name} - Knowledge Graph

This directory contains a navigable knowledge graph of content
from [{domain}]({base_url}).

Each page includes bidirectional links in YAML frontmatter
(`links_to` and `links_from`) enabling graph traversal.

**Total pages:** {count}
**Sections:** {comma-separated section names}

## Resources

- [llms.txt](llms.txt) - Machine-readable content index
- [pages/](pages/) - All crawled pages with graph metadata

## Content by Section

- **{Section}**: {count} pages
- **{Section}**: {count} pages
```

#### Additional Requirements

- If a registry entry has no title, derive one from the URL slug: `/blog/my-great-post` becomes "My Great Post"
- Sort sections alphabetically
- Sort pages within sections alphabetically by title
- Root-level pages (no path segment beyond domain) go in a "Root" or "General" section

### Step 3: Run the Script

```bash
python3 {output_dir}/generate_index_script.py
```

Save the script in the output directory alongside the other scripts.

### Step 4: Report Results

After generation, report:

- `llms.txt` location and total entry count
- `index.md` location
- Section breakdown with page counts
- Confirm the output directory is now a complete, self-contained knowledge graph

## Final Output Structure

After all three skills have run (crawl, build-graph, generate-index), the output directory is a complete knowledge graph:

```
output/
├── llms.txt                # Machine-readable index (llms.txt convention)
├── index.md                # Human-readable landing page
├── registry.json           # URL -> filepath mapping
├── crawl_script.py         # Custom crawl script (for re-runs)
├── build_graph_script.py   # Custom graph builder (for re-runs)
├── generate_index_script.py # Custom index generator (for re-runs)
└── pages/
    └── example.com/
        ├── index.md              # Root page with links_to + links_from
        ├── blog/
        │   ├── first-post.md     # Has links_to + links_from
        │   └── second-post.md    # Has links_to + links_from
        └── docs/
            └── getting-started.md # Has links_to + links_from
```

This output is a complete, portable knowledge graph that works:

- **Locally** as plain markdown files readable by any text editor
- **In Obsidian** as a vault (open the `output/` folder) with graph visualization
- **For LLMs** via `llms.txt` discovery and frontmatter-based graph navigation
- **For any tool** that reads markdown with YAML frontmatter
