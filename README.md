# Web Memory Graph

A Claude Code plugin that turns any website into a **persistent, navigable memory** — a lightweight markdown wiki with bidirectional links that Claude can traverse like a local codebase.

## The Problem

When Claude reads web content today, it's lossy and disconnected:

- **WebFetch** runs pages through a secondary LLM, losing ~21% of content and all navigation
- **Web Search** returns shallow snippets with no depth
- **JS-rendered pages** (SPAs, React sites) are completely unreadable by standard fetch

## The Solution

Memory graphs give Claude **full content, zero loss, structured navigation** — in 90% fewer tokens than raw HTML. Each website becomes a clean markdown wiki with:

- **Bidirectional links** — every page knows what it links to and what links back
- **YAML frontmatter** — structured metadata Claude can grep and filter
- **Gated discovery** — read the index, find relevant pages, follow links (just like navigating a codebase)
- **Persistent across sessions** — crawl once, use forever, in any project

## What You Can Do

- **"Save this site for reference"** — build a persistent memory of any public website
- **"Research this competitor"** — deep content analysis, not surface-level summaries
- **"I can't read this site"** — JS-rendered pages that WebFetch can't handle
- **"Build me a knowledge base"** — collect multiple site memories like a library
- **"Drop this into my project"** — portable `.md` files, zero dependencies

## Skills

| Skill | Command | Purpose |
|-------|---------|---------|
| **Firecrawl Setup** | `/firecrawl-setup` | One-time setup of the scraping engine (Docker or cloud) |
| **Crawl** | `/crawl` | Crawl a website into clean markdown with metadata |
| **Build Graph** | `/build-graph` | Wire up bidirectional navigation links between pages |
| **Generate Index** | `/generate-index` | Create llms.txt + index.md entry points |

## Quick Start

Just describe what you need — Claude picks the right skills:

```
"Crawl smallbiztrends.com and build a knowledge graph"
"Save this documentation site so I can reference it later"
"I need to understand everything on competitor.com"
```

Or run the pipeline manually:
```
/firecrawl-setup              # One-time Docker setup
/crawl https://example.com    # Crawl the site
/build-graph                  # Add navigation links
/generate-index               # Create discovery indexes
```

## What You Get

```
output/
├── llms.txt              # Machine-readable index (llms.txt convention)
├── index.md              # Human-readable landing page
├── registry.json         # URL → filepath mapping
└── pages/
    └── example.com/      # Domain = top-level folder
        ├── index.md
        ├── blog/         # URL silos = subdirectories
        │   ├── first-post.md
        │   └── second-post.md
        └── docs/
            └── getting-started.md
```

Each page has structured navigation metadata:
```yaml
---
title: "My Blog Post"
canonical_url: https://example.com/blog/my-post
links_to:
  - ./related-post.md
  - ../docs/api-reference.md
links_from:
  - title: "Getting Started Guide"
    path: ../docs/getting-started.md
---
```

## How Claude Traverses a Memory Graph

The same pattern Claude already uses to navigate codebases:

```
User asks a question
→ Claude reads index.md / llms.txt (like scanning folder names)
→ Finds relevant pages via frontmatter grep (like searching code)
→ Reads those pages (full content, not summaries)
→ Follows links_to / links_from for related context
→ Answers with deep knowledge, minimal token waste
```

## Portability

Memory graphs are just `.md` files — they work everywhere:

- **Claude Code** — drop the folder into any project as context
- **Obsidian** — open as a vault, visualize the graph, browse with backlinks
- **GitHub Pages** — deploy for other LLMs to consume via llms.txt
- **Any markdown tool** — zero dependencies, standard YAML frontmatter

## Requirements

- Docker (for self-hosted Firecrawl) — or a [Firecrawl cloud API key](https://firecrawl.dev)
- Python 3.10+

## How It Works

Claude dynamically writes scripts tailored to each website's structure — not one-size-fits-all. The plugin provides reference docs, example implementations, and step-by-step workflows. Claude reads them, analyzes the target site, and generates custom crawl/graph/index scripts.

## License

MIT
