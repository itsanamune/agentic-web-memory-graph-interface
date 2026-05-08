# Web Memory Graph

A Claude Code plugin with **two halves that compose into one workflow**:

1. **Memory Graphs** — turn any website into a persistent, navigable markdown wiki Claude can traverse like a local codebase.
2. **Skill Creator Prime** — turn that wiki (or any spec) into a packaged, evaluated Claude Skill, end-to-end.

The combined pitch: **crawl a source of truth → ground a skill in it → ship.** No more skills hallucinating APIs from training data.

## The Problem

Two related gaps in how Claude works with external knowledge today:

- **Reading the web is lossy.** `WebFetch` runs pages through a secondary LLM and drops ~21% of content + all navigation. Web Search returns shallow snippets. JS-rendered pages are unreadable by standard fetch.
- **Authoring skills is ad-hoc.** Most SKILL.md files are written from memory or vibes, with no structured intake, no evals, no benchmark loop, and no guarantee they reflect the actual library/site/spec they're supposed to wrap.

## The Solution

**Memory graphs** give Claude full content, zero loss, structured navigation — in ~90% fewer tokens than raw HTML. Each site becomes a markdown wiki with:

- **Bidirectional links** — every page knows what it links to and what links back
- **YAML frontmatter** — structured metadata Claude can grep and filter
- **Gated discovery** — read the index, find relevant pages, follow links (like navigating a codebase)
- **Persistent across sessions** — crawl once, use forever, in any project

**Skill Creator Prime** then turns that graph into a real, shippable skill via a guided pipeline:

- **Intake Q&A** — extracts use case, triggers, output format, architecture before a line is written
- **Static vs. Living Skills decision** — figures out whether the skill should ship with bundled context or pull from a live source
- **Self-QA delivery gates** baked into the SKILL.md itself, not bolted on after
- **Eval + benchmark loop** — test cases, scoring, iteration until the skill actually performs
- **Description optimization + packaging** as a `.skill` file ready to install

## What You Can Do

- **"Save this site for reference"** — build a persistent memory of any public website
- **"Research this competitor"** — deep content analysis, not surface-level summaries
- **"I can't read this site"** — JS-rendered pages that WebFetch can't handle
- **"Build me a knowledge base"** — collect multiple site memories like a library
- **"Crawl the Stripe docs and turn them into a skill"** — the full combo flow
- **"Help me build a Claude skill for X"** — skip the crawl, run skill-creator-prime standalone
- **"Drop this into my project"** — portable `.md` files + `.skill` packages, zero dependencies

## Skills

| Skill | Command | Purpose |
|-------|---------|---------|
| **Firecrawl Setup** | `/firecrawl-setup` | One-time setup of the scraping engine (Docker or cloud) |
| **Crawl** | `/crawl` | Crawl a website into clean markdown with metadata |
| **Build Graph** | `/build-graph` | Wire up bidirectional navigation links between pages |
| **Generate Index** | `/generate-index` | Create llms.txt + index.md entry points |
| **Skill Creator Prime** | `/skill-creator-prime` | Author new Claude Skills end-to-end (intake → SKILL.md → evals → package), optionally grounded in a memory graph |

## Quick Start

Just describe what you need — Claude picks the right skills:

```
"Crawl smallbiztrends.com and build a knowledge graph"
"Save this documentation site so I can reference it later"
"I need to understand everything on competitor.com"
"Crawl the Firecrawl docs and turn them into a skill"
```

Or run the pipeline manually:
```
/firecrawl-setup              # One-time Docker setup
/crawl https://example.com    # Crawl the site
/build-graph                  # Add navigation links
/generate-index               # Create discovery indexes
/skill-creator-prime          # Turn the graph (or any spec) into a packaged skill
```

### Combo: web → memory graph → skill

The two halves of this plugin are designed to compose:

1. `/crawl` + `/build-graph` + `/generate-index` — turn a docs site or reference into a clean, traversible memory graph
2. `/skill-creator-prime` — point it at that graph as source-of-truth so the resulting SKILL.md and reference files are grounded in the crawl, not training data

This is the workflow for shipping skills that stay accurate to a specific external source (an SDK, a framework, an internal wiki) without hallucinating APIs.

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
