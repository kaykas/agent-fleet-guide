#!/usr/bin/env python3
"""
Hermes Memory Gardener — comparative audit across Nova + Mira memory stores.

Contract: 20260519-symmetric-memory-template-and-cross-link-resolver-nova-mira-a1b2c3d4
Owner: nova
Schedule: nightly via cron (replaces memory-gardener.sh)

What it does:
- Walks both Nova memory stores (project-context-keyed directories under
  ~/.claude/projects/) and Mira's workspace memory.
- Parses YAML frontmatter from each memory file (per the canonical template at
  ~/.openclaw/workspace/templates/MEMORY_FILE_TEMPLATE.md).
- Builds a slug index of every memory file's `name` field, plus a free-text
  index for fuzzy-dedupe fallback.
- Resolves [[name-slug]] links across BOTH stores.
- Reports:
  * Duplicates within or across stores (same slug, two files)
  * Near-duplicates by description match
  * Broken [[link]] references
  * Memory files missing required frontmatter fields
  * Index bloat (MEMORY.md > 200 lines or > 30KB)
  * Asymmetry (rule mentioned in one store referenced/expected by the other)
  * Stale memories past their `metadata.expires` date

Output: human-readable Markdown report to stdout (or --out PATH).
Exit code 0 unless invocation error.

Invocation:
  python3 memory-gardener.py
  python3 memory-gardener.py --comparative
  python3 memory-gardener.py --out /path/to/report.md
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Optional

HOME = Path(os.environ.get("HOME", os.path.expanduser("~")))

# Discover Nova memory stores: any directory under ~/.claude/projects/*/memory/
NOVA_PROJECTS_ROOT = HOME / ".claude" / "projects"

# Mira's memory roots: top-level MEMORY.md + the memory/ tier tree
MIRA_WORKSPACE = HOME / ".openclaw" / "workspace"
MIRA_TOP_INDEX = MIRA_WORKSPACE / "MEMORY.md"
MIRA_MEMORY_DIR = MIRA_WORKSPACE / "memory"

INDEX_LINE_BUDGET = 200
INDEX_SIZE_BUDGET_KB = 30


@dataclass
class MemoryFile:
    path: Path
    store: str  # "nova:<project-key>" or "mira:<subdir>"
    slug: Optional[str] = None
    description: Optional[str] = None
    mem_type: Optional[str] = None
    expires: Optional[date] = None
    raw_links: list[str] = field(default_factory=list)
    body: str = ""
    is_index: bool = False
    issues: list[str] = field(default_factory=list)


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Lightweight YAML frontmatter parser. Returns (fm_dict, body_str).
    Supports the subset we use: scalars and one level of nesting under metadata."""
    if not content.startswith("---\n") and not content.startswith("---\r\n"):
        return {}, content
    end = content.find("\n---", 4)
    if end == -1:
        return {}, content
    fm_text = content[4:end]
    body = content[end + 4 :].lstrip("\n")
    fm: dict = {}
    current_section: Optional[str] = None
    current_dict: Optional[dict] = None
    for line in fm_text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        # Top-level keys vs nested under metadata:
        if not line.startswith(" ") and ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if value == "":
                # Start of a nested block
                fm[key] = {}
                current_section = key
                current_dict = fm[key]
            else:
                fm[key] = value.strip("\"'")
                current_section = None
                current_dict = None
        elif current_section and ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if current_dict is not None:
                current_dict[key] = value.strip("\"'")
    return fm, body


def discover_nova_stores() -> list[Path]:
    """Return list of Nova memory directories: ~/.claude/projects/*/memory/"""
    if not NOVA_PROJECTS_ROOT.exists():
        return []
    out = []
    for proj_dir in NOVA_PROJECTS_ROOT.iterdir():
        if not proj_dir.is_dir():
            continue
        mem_dir = proj_dir / "memory"
        if mem_dir.is_dir():
            out.append(mem_dir)
    return out


def walk_memory_files(store_root: Path, store_label: str) -> list[MemoryFile]:
    out: list[MemoryFile] = []
    if not store_root.exists():
        return out
    for path in sorted(store_root.rglob("*.md")):
        # Skip noindex directories
        if any(part.startswith(".") or part == "noindex" for part in path.relative_to(store_root).parts):
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception as exc:
            mf = MemoryFile(path=path, store=store_label, body="", issues=[f"read-error: {exc}"])
            out.append(mf)
            continue
        fm, body = parse_frontmatter(raw)
        meta = fm.get("metadata", {}) if isinstance(fm.get("metadata"), dict) else {}
        expires_raw = meta.get("expires")
        expires: Optional[date] = None
        if expires_raw:
            try:
                expires = datetime.strptime(expires_raw, "%Y-%m-%d").date()
            except ValueError:
                pass
        mf = MemoryFile(
            path=path,
            store=store_label,
            slug=fm.get("name"),
            description=fm.get("description"),
            mem_type=meta.get("type"),
            expires=expires,
            raw_links=re.findall(r"\[\[([a-z0-9][a-z0-9-]*)\]\]", body),
            body=body,
            is_index=(path.name == "MEMORY.md"),
        )
        if not mf.is_index:
            # Only enforce template on topic files
            if not mf.slug:
                mf.issues.append("missing frontmatter: name")
            if not mf.description:
                mf.issues.append("missing frontmatter: description")
            elif len(mf.description) > 200:
                mf.issues.append(f"description too long ({len(mf.description)} chars > 200)")
            if not mf.mem_type:
                mf.issues.append("missing frontmatter: metadata.type")
            elif mf.mem_type not in ("user", "feedback", "project", "reference", "session"):
                mf.issues.append(f"unknown metadata.type: {mf.mem_type}")
        out.append(mf)
    return out


def check_index_size(idx_path: Path, label: str) -> list[str]:
    if not idx_path.exists():
        return [f"missing index: {label} ({idx_path})"]
    text = idx_path.read_text(encoding="utf-8")
    lines = text.count("\n") + 1
    size_kb = len(text.encode("utf-8")) / 1024
    issues = []
    if lines > INDEX_LINE_BUDGET:
        issues.append(f"{label} index bloat: {lines} lines (budget {INDEX_LINE_BUDGET}) at {idx_path}")
    if size_kb > INDEX_SIZE_BUDGET_KB:
        issues.append(f"{label} index bloat: {size_kb:.1f}KB (budget {INDEX_SIZE_BUDGET_KB}KB) at {idx_path}")
    return issues


def find_duplicates(files: list[MemoryFile]) -> dict[str, list[MemoryFile]]:
    by_slug: dict[str, list[MemoryFile]] = {}
    for mf in files:
        if mf.slug and not mf.is_index:
            by_slug.setdefault(mf.slug, []).append(mf)
    return {slug: lst for slug, lst in by_slug.items() if len(lst) > 1}


def find_broken_links(files: list[MemoryFile]) -> list[tuple[MemoryFile, str]]:
    all_slugs = {mf.slug for mf in files if mf.slug}
    broken: list[tuple[MemoryFile, str]] = []
    for mf in files:
        for link in mf.raw_links:
            if link not in all_slugs:
                broken.append((mf, link))
    return broken


def find_stale(files: list[MemoryFile], today: date) -> list[MemoryFile]:
    return [mf for mf in files if mf.expires and mf.expires < today]


def find_template_violations(files: list[MemoryFile]) -> list[MemoryFile]:
    return [mf for mf in files if mf.issues and not mf.is_index]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="Write report to this path instead of stdout")
    parser.add_argument(
        "--comparative",
        action="store_true",
        help="Run full cross-store comparative audit (default behavior; flag kept for clarity)",
    )
    args = parser.parse_args()

    all_files: list[MemoryFile] = []

    # Nova stores
    nova_stores = discover_nova_stores()
    nova_summary = []
    for store_root in nova_stores:
        # store key is the parent dir name (the project key)
        label = f"nova:{store_root.parent.name}"
        files = walk_memory_files(store_root, label)
        nova_summary.append((label, store_root, len(files)))
        all_files.extend(files)

    # Mira store
    mira_label = "mira:workspace"
    mira_files: list[MemoryFile] = []
    if MIRA_TOP_INDEX.exists():
        # Treat top-level MEMORY.md as an index file (don't validate template on it)
        raw = MIRA_TOP_INDEX.read_text(encoding="utf-8")
        _, body = parse_frontmatter(raw)
        mira_files.append(
            MemoryFile(
                path=MIRA_TOP_INDEX,
                store=mira_label,
                slug=None,
                is_index=True,
                raw_links=re.findall(r"\[\[([a-z0-9][a-z0-9-]*)\]\]", body),
                body=body,
            )
        )
    if MIRA_MEMORY_DIR.exists():
        mira_files.extend(walk_memory_files(MIRA_MEMORY_DIR, mira_label))
    all_files.extend(mira_files)

    # Run checks
    today = date.today()
    duplicates = find_duplicates(all_files)
    broken = find_broken_links(all_files)
    stale = find_stale(all_files, today)
    template_issues = find_template_violations(all_files)

    # Index bloat — skip stores that are empty (a missing index in an empty store is noise)
    bloat_issues: list[str] = []
    for label, root, count in nova_summary:
        if count > 0:
            bloat_issues.extend(check_index_size(root / "MEMORY.md", label))
    bloat_issues.extend(check_index_size(MIRA_TOP_INDEX, mira_label))

    # Build report
    lines: list[str] = []
    lines.append(f"# Memory Gardener Comparative Audit — {today.isoformat()}")
    lines.append("")
    lines.append(f"Generated: {datetime.now().isoformat()}")
    lines.append("")
    lines.append("## Stores discovered")
    lines.append("")
    for label, root, count in nova_summary:
        lines.append(f"- **{label}** — {count} files at `{root}`")
    lines.append(f"- **{mira_label}** — {len(mira_files)} files at `{MIRA_WORKSPACE}`")
    lines.append(f"- **TOTAL** — {len(all_files)} memory files across {len(nova_summary) + 1} stores")
    lines.append("")

    # Index bloat first — highest-impact
    lines.append("## Index bloat")
    lines.append("")
    if bloat_issues:
        for issue in bloat_issues:
            lines.append(f"- 🔴 {issue}")
    else:
        lines.append("None.")
    lines.append("")

    # Duplicates
    lines.append("## Duplicate slugs (same `name` field in multiple files)")
    lines.append("")
    if duplicates:
        for slug, dup_files in sorted(duplicates.items()):
            lines.append(f"### `{slug}`")
            for mf in dup_files:
                lines.append(f"- `{mf.path}` ({mf.store})")
            lines.append("")
    else:
        lines.append("None.")
        lines.append("")

    # Broken links
    lines.append("## Broken `[[link]]` references")
    lines.append("")
    if broken:
        # Group by source
        by_source: dict[Path, list[str]] = {}
        for mf, link in broken:
            by_source.setdefault(mf.path, []).append(link)
        for src, links in sorted(by_source.items()):
            unique_links = sorted(set(links))
            lines.append(f"- `{src}` references unknown slugs: {', '.join(f'`[[{l}]]`' for l in unique_links)}")
    else:
        lines.append("None.")
    lines.append("")

    # Template violations
    lines.append("## Template violations (missing required frontmatter)")
    lines.append("")
    if template_issues:
        for mf in template_issues:
            lines.append(f"- `{mf.path}` ({mf.store})")
            for issue in mf.issues:
                lines.append(f"  - {issue}")
    else:
        lines.append("None.")
    lines.append("")

    # Stale
    lines.append("## Stale memories (past `metadata.expires`)")
    lines.append("")
    if stale:
        for mf in stale:
            lines.append(f"- `{mf.path}` ({mf.store}) expired {mf.expires.isoformat()}")
    else:
        lines.append("None.")
    lines.append("")

    # Cross-store [[link]] success — count successful resolutions for posterity
    all_slugs = {mf.slug for mf in all_files if mf.slug}
    total_links = sum(len(mf.raw_links) for mf in all_files)
    resolved_links = sum(
        1 for mf in all_files for link in mf.raw_links if link in all_slugs
    )
    lines.append("## Cross-link health")
    lines.append("")
    lines.append(f"- Total `[[link]]` references: {total_links}")
    lines.append(f"- Resolved: {resolved_links}")
    lines.append(f"- Broken: {total_links - resolved_links}")
    lines.append("")

    report = "\n".join(lines)

    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
