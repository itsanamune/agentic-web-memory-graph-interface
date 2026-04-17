"""
Index generator — creates llms.txt and index.md from the URL registry.

Usage:
    python generate_index.py \\
        --registry ./output/registry.json \\
        --output-dir ./output \\
        --site-name "My Site"

Reads the registry, groups entries by section (silo), and generates:
  - llms.txt:  machine-readable index following the llms.txt spec
  - index.md:  human-readable table of contents with links
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


# ---------------------------------------------------------------------------
# Registry loader (lightweight — no URLRegistry dependency needed)
# ---------------------------------------------------------------------------

def load_registry(path: Path) -> dict[str, dict]:
    """Load the registry JSON and return the raw dict."""
    if not path.exists():
        raise FileNotFoundError(f"Registry not found: {path}")
    return json.loads(path.read_text())


def group_by_section(registry: dict[str, dict]) -> dict[str, list[dict]]:
    """Group registry entries by silo (second path segment in filepath).

    Entries at the domain root are placed under ``_root``.
    """
    sections: dict[str, list[dict]] = {}
    for url, entry in registry.items():
        parts = entry["filepath"].split("/")
        # parts[0] might be "pages", parts[1] = domain, parts[2] = section
        # Find the section after the domain
        # Typical filepath: "pages/example.com/blog/post.md"
        non_empty = [p for p in parts if p]
        # Skip leading "pages" and domain segments
        domain_idx = -1
        for i, part in enumerate(non_empty):
            if "." in part and not part.endswith(".md"):
                domain_idx = i
                break
        if domain_idx >= 0 and domain_idx + 1 < len(non_empty):
            next_part = non_empty[domain_idx + 1]
            if next_part.endswith(".md"):
                section = "_root"
            else:
                section = next_part
        else:
            section = "_root"

        sections.setdefault(section, []).append({**entry, "url": url})

    return sections


def derive_domain(registry: dict[str, dict]) -> str:
    """Extract the domain from the first URL in the registry."""
    if not registry:
        return "unknown"
    first_url = next(iter(registry))
    return urlparse(first_url).hostname or "unknown"


# ---------------------------------------------------------------------------
# llms.txt generator
# ---------------------------------------------------------------------------

def generate_llms_txt(
    sections: dict[str, list[dict]],
    site_name: str,
    domain: str,
) -> str:
    """Generate a machine-readable llms.txt index.

    Follows the llms.txt proposal format:
        # Site Name
        > Brief description

        ## Section
        - [Title](url): description
    """
    lines: list[str] = []
    lines.append(f"# {site_name}")
    lines.append(f"> Knowledge base for {domain}")
    lines.append("")

    total = sum(len(entries) for entries in sections.values())
    lines.append(f"Total pages: {total}")
    lines.append(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}")
    lines.append("")

    for section_name in sorted(sections):
        entries = sorted(sections[section_name], key=lambda e: e.get("title", ""))
        display_name = section_name.replace("_", " ").title()
        if section_name == "_root":
            display_name = "General"

        lines.append(f"## {display_name}")
        for entry in entries:
            title = entry.get("title", "Untitled")
            url = entry.get("url", "")
            # Use filepath as the local reference
            filepath = entry.get("filepath", "")
            lines.append(f"- [{title}]({filepath}): {url}")
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# index.md generator
# ---------------------------------------------------------------------------

def generate_index_md(
    sections: dict[str, list[dict]],
    site_name: str,
    domain: str,
) -> str:
    """Generate a human-readable index.md table of contents."""
    lines: list[str] = []
    lines.append(f"# {site_name}")
    lines.append("")
    lines.append(f"Crawled from **{domain}**.")
    lines.append("")

    total = sum(len(entries) for entries in sections.values())
    lines.append(f"**{total} pages** across **{len(sections)} sections**.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Table of contents
    lines.append("## Sections")
    lines.append("")
    for section_name in sorted(sections):
        display_name = section_name.replace("_", " ").title()
        if section_name == "_root":
            display_name = "General"
        count = len(sections[section_name])
        anchor = section_name.lower().replace(" ", "-")
        lines.append(f"- [{display_name}](#{anchor}) ({count} pages)")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Section details
    for section_name in sorted(sections):
        entries = sorted(sections[section_name], key=lambda e: e.get("title", ""))
        display_name = section_name.replace("_", " ").title()
        if section_name == "_root":
            display_name = "General"

        lines.append(f"## {display_name}")
        lines.append("")
        for entry in entries:
            title = entry.get("title", "Untitled")
            filepath = entry.get("filepath", "")
            lines.append(f"- [{title}]({filepath})")
        lines.append("")

    # Footer
    lines.append("---")
    lines.append("")
    lines.append(
        f"*Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*"
    )
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate llms.txt and index.md from the URL registry.",
    )
    parser.add_argument("--registry", default="./output/registry.json", help="Path to registry JSON")
    parser.add_argument("--output-dir", default="./output", help="Output directory for generated files")
    parser.add_argument("--site-name", default="", help="Site name for the index header")

    args = parser.parse_args()

    registry_path = Path(args.registry)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load registry
    registry = load_registry(registry_path)
    if not registry:
        print("[!] Registry is empty — nothing to index.")
        return

    print(f"[*] Loaded {len(registry)} entries from {registry_path}")

    # Derive metadata
    domain = derive_domain(registry)
    site_name = args.site_name or domain.replace(".", " ").title()

    # Group by section
    sections = group_by_section(registry)
    print(f"    {len(sections)} sections: {', '.join(sorted(sections))}")

    # Generate llms.txt
    llms_txt = generate_llms_txt(sections, site_name, domain)
    llms_path = output_dir / "llms.txt"
    llms_path.write_text(llms_txt)
    print(f"[+] Generated {llms_path} ({len(llms_txt)} chars)")

    # Generate index.md
    index_md = generate_index_md(sections, site_name, domain)
    index_path = output_dir / "index.md"
    index_path.write_text(index_md)
    print(f"[+] Generated {index_path} ({len(index_md)} chars)")

    print(f"\n[+] Done — index files written to {output_dir.resolve()}")


if __name__ == "__main__":
    main()
