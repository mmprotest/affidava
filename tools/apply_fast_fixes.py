#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple


RELEASE_BADGE = "[![Release](https://img.shields.io/github/v/release/mmprotest/affidava)](https://github.com/mmprotest/affidava/releases)"
LICENSE_BADGE = "[![License](https://img.shields.io/github/license/mmprotest/affidava)](LICENSE)"
DOCS_LINE = "Open the interactive API docs: https://localhost:8000/docs"
QUALITY_TODO = "> TODO: Add coverage reporting (pytest --cov) and a Codecov/Coveralls badge once wired."


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    readme_path = repo_root / "README.md"
    if not readme_path.exists():
        print("README.md not found, skipping fast fixes.")
        return 0

    with readme_path.open("r", encoding="utf-8", newline="") as fh:
        original_text = fh.read()

    newline = "\r\n" if "\r\n" in original_text else "\n"

    text = original_text
    summaries: List[str] = []
    changed = False

    text, badge_summary, badge_changed = ensure_badges(text, newline)
    summaries.append(f"Badges: {badge_summary}")
    changed |= badge_changed

    text, quickstart_summary, quickstart_changed = reorder_quickstart(text, newline)
    summaries.append(f"Quickstart: {quickstart_summary}")
    changed |= quickstart_changed

    text, quality_summary, quality_changed = ensure_quality_todo(text, newline)
    summaries.append(f"Quality TODO: {quality_summary}")
    changed |= quality_changed

    text, gif_summary, gif_changed = ensure_demo_gif(text, newline)
    summaries.append(f"Demo GIF: {gif_summary}")
    changed |= gif_changed

    if changed and text != original_text:
        with readme_path.open("w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        status = "README.md updated."
    else:
        status = "README.md already up to date."

    print(status)
    for line in summaries:
        print(line)

    return 0


def ensure_badges(text: str, newline: str) -> Tuple[str, str, bool]:
    lines = text.splitlines(True)
    h1_index = next((i for i, line in enumerate(lines) if line.lstrip().startswith("# ")), None)
    if h1_index is None:
        return text, "missing H1 heading", False

    badge_urls = {
        "release": "https://img.shields.io/github/v/release/mmprotest/affidava",
        "license": "https://img.shields.io/github/license/mmprotest/affidava",
    }
    badge_map = {"release": RELEASE_BADGE, "license": LICENSE_BADGE}
    present = {name: (badge_urls[name] in text) for name in badge_urls}
    to_add = [name for name, exists in present.items() if not exists]

    insert_index = h1_index + 1
    if to_add:
        new_lines = [f"{badge_map[name]}{newline}" for name in to_add]
        lines[insert_index:insert_index] = new_lines

    changed = tidy_badge_block(lines, h1_index, newline)

    new_text = "".join(lines)
    if new_text == text:
        return text, "already present", False

    if to_add:
        added_labels = ", ".join(sorted(name for name in to_add))
        summary = f"added {added_labels} badge(s)"
    elif changed:
        summary = "normalized badge spacing"
    else:
        summary = "already present"

    return new_text, summary, True


def tidy_badge_block(lines: List[str], h1_index: int, newline: str) -> bool:
    def is_badge_line(value: str) -> bool:
        stripped = value.strip()
        return bool(stripped) and (
            stripped.startswith("![")
            or stripped.startswith("[![")
            or "img.shields.io" in stripped
            or stripped.startswith("<img")
        )

    block_start = h1_index + 1
    block_end = block_start
    while block_end < len(lines) and (is_badge_line(lines[block_end]) or not lines[block_end].strip()):
        block_end += 1

    original_slice = lines[block_start:block_end]
    badge_lines = [line for line in original_slice if line.strip()]
    changed = original_slice != badge_lines
    if changed:
        lines[block_start:block_end] = badge_lines
        block_end = block_start + len(badge_lines)
    else:
        block_end = block_start + len(badge_lines)

    if block_end >= len(lines):
        lines.append(newline)
        changed = True
    else:
        if lines[block_end].strip():
            lines.insert(block_end, newline)
            changed = True
        else:
            # collapse multiple blank lines after block
            while block_end + 1 < len(lines) and not lines[block_end + 1].strip():
                del lines[block_end + 1]
                changed = True

    return changed


def reorder_quickstart(text: str, newline: str) -> Tuple[str, str, bool]:
    section_info = find_section(text, ["quickstart", "quick start", "getting started"])
    if section_info is None:
        return text, "section not found", False

    heading_start, content_start, content_end, _ = section_info
    section_text = text[content_start:content_end]

    step_pattern = re.compile(r"^\s*(\d+)\.\s*(.*)$", re.MULTILINE)
    matches = list(step_pattern.finditer(section_text))
    if not matches:
        return text, "no steps detected", False

    pre_text = section_text[:matches[0].start()]
    post_text = section_text[matches[-1].end():]

    steps: List[Tuple[str, str, str]] = []
    for index, match in enumerate(matches):
        content = match.group(2).strip()
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(section_text)
        body = section_text[body_start:body_end]
        steps.append((match.group(1), content, body))

    prereq_line: Optional[str] = None
    prereq_body = ""
    tls_notes: List[str] = []
    verify_notes: List[str] = []
    additional_steps: List[Tuple[str, str]] = []
    found_tls = False
    found_compose = False
    found_verify = False

    tls_keywords = ("tls", "cert", "openssl", "mkcert")
    compose_keywords = ("docker compose", "docker-compose", "compose up", "bring up the stack")
    verify_keywords = ("livez", "readyz", "health", "curl")

    for idx, (_, content, body) in enumerate(steps):
        lower = content.lower()
        if idx == 0 and prereq_line is None:
            prereq_line = content
            prereq_body = body
            continue
        if not found_tls and any(keyword in lower for keyword in tls_keywords):
            found_tls = True
            if not content.lower().startswith("generate tls certs"):
                tls_notes.append(content)
            tls_notes.extend(collect_notes(body))
            continue
        if not found_compose and any(keyword in lower for keyword in compose_keywords):
            found_compose = True
            continue
        if not found_verify and any(keyword in lower for keyword in verify_keywords):
            found_verify = True
            if not content.lower().startswith("verify health"):
                verify_notes.append(content)
            verify_notes.extend(collect_notes(body))
            continue
        additional_steps.append((content, body))

    tls_notes = prepare_notes(tls_notes)
    verify_notes = prepare_notes([note for note in verify_notes if note.strip()])
    verify_notes = [
        note
        for note in verify_notes
        if note.lower() not in {DOCS_LINE.lower(), "verify health:"}
    ]

    step_blocks: List[str] = []
    next_step_number = 1

    if prereq_line:
        step_blocks.append(build_simple_step(next_step_number, prereq_line, prereq_body, newline))
        next_step_number += 1
    else:
        # ensure numbering starts at 1 even if missing
        prereq_line = None

    step_blocks.append(build_tls_step(next_step_number, tls_notes, newline))
    next_step_number += 1

    step_blocks.append(build_compose_step(next_step_number, newline))
    next_step_number += 1

    step_blocks.append(build_verify_step(next_step_number, verify_notes, newline))
    next_step_number += 1

    for content, body in additional_steps:
        step_blocks.append(build_simple_step(next_step_number, content, body, newline))
        next_step_number += 1

    new_section_body = (newline * 2).join(block for block in step_blocks if block)

    parts: List[str] = []
    if pre_text.strip():
        parts.append(pre_text.strip())
    parts.append(new_section_body)
    if post_text.strip():
        parts.append(post_text.strip())

    new_section_text = (newline * 2).join(parts).strip()
    if new_section_text:
        new_section_text += newline

    new_text = text[:content_start] + new_section_text + text[content_end:]
    if new_text == text:
        return text, "already ordered", False

    had_docs_line = DOCS_LINE in section_text
    summary_bits = ["restructured steps"]
    if not found_tls:
        summary_bits.append("inserted TLS snippet")
    if not found_compose:
        summary_bits.append("inserted compose snippet")
    if not found_verify:
        summary_bits.append("inserted verify snippet")
    summary_bits.append("docs link ensured" if had_docs_line else "added docs link")

    summary = "; ".join(summary_bits)
    return new_text, summary, True


def ensure_quality_todo(text: str, newline: str) -> Tuple[str, str, bool]:
    if QUALITY_TODO in text:
        return text, "already present", False

    section_info = find_section(text, ["quality", "testing"])
    if section_info:
        _, content_start, content_end, _ = section_info
        section_body = text[content_start:content_end]
        remaining = section_body.lstrip("\r\n")
        new_body = f"{newline}{QUALITY_TODO}{newline}"
        if remaining:
            new_body += newline + remaining
        new_text = text[:content_start] + new_body + text[content_end:]
        return new_text, "added note to existing section", True

    insert_pos = find_post_badges_position(text, newline)
    snippet = f"## Quality{newline}{newline}{QUALITY_TODO}{newline}{newline}"
    prefix = text[:insert_pos]
    suffix = text[insert_pos:]
    if prefix and not prefix.endswith(newline):
        snippet = newline + snippet
    new_text = prefix + snippet + suffix
    return new_text, "created Quality section", True


def ensure_demo_gif(text: str, newline: str) -> Tuple[str, str, bool]:
    if re.search(r"\.gif", text, re.IGNORECASE):
        return text, "already present", False

    insert_pos = find_post_badges_position(text, newline)
    first_paragraph_end = text.find(newline * 2, insert_pos)
    if first_paragraph_end == -1:
        first_paragraph_end = len(text)
    else:
        first_paragraph_end += len(newline) * 2

    prefix = text[:first_paragraph_end]
    suffix = text[first_paragraph_end:]
    snippet = f"{'' if prefix.endswith(newline) else newline}![Affidava demo](assets/demo.gif){newline}{newline}"
    new_text = prefix + snippet + suffix
    return new_text, "added placeholder", True


def find_section(text: str, names: Sequence[str]) -> Optional[Tuple[int, int, int, int]]:
    pattern = re.compile(r"^(#{1,6})\s*(.+?)\s*$", re.MULTILINE)
    lower_names = [name.lower() for name in names]
    for match in pattern.finditer(text):
        title = re.sub(r"\s+", " ", match.group(2)).strip().lower()
        if any(name in title for name in lower_names):
            level = len(match.group(1))
            content_start = match.end()
            if text[content_start:content_start + 2] == "\r\n":
                content_start += 2
            elif text[content_start:content_start + 1] in {"\n", "\r"}:
                content_start += 1
            next_heading = next(
                (next_match.start() for next_match in pattern.finditer(text, match.end()) if len(next_match.group(1)) <= level),
                len(text),
            )
            return match.start(), content_start, next_heading, level
    return None


def collect_notes(body: str) -> List[str]:
    if not body:
        return []
    notes: List[str] = []
    in_code = False
    for raw_line in body.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not stripped:
            continue
        if stripped.startswith("- ") or stripped.startswith("* "):
            notes.append(stripped[2:].strip())
        else:
            notes.append(stripped)
    return notes


def normalize_note(note: str) -> str:
    cleaned = note.strip()
    cleaned = re.sub(r"^[-*]\s*", "", cleaned)
    cleaned = re.sub(r"^\d+\.\s*", "", cleaned)
    return cleaned.strip()


def prepare_notes(notes: Sequence[str]) -> List[str]:
    cleaned: List[str] = []
    for note in notes:
        normalized = normalize_note(note)
        if normalized:
            cleaned.append(normalized)
    deduped: List[str] = []
    seen = set()
    for note in cleaned:
        key = note.lower()
        if key not in seen:
            deduped.append(note)
            seen.add(key)
    return deduped


def build_simple_step(number: int, content: str, body: str, newline: str) -> str:
    lines = [f"{number}. {content}"]
    body_text = body.strip("\r\n")
    if body_text:
        lines.append("")
        for line in body_text.splitlines():
            lines.append(f"   {line.rstrip()}")
    return newline.join(lines)


def build_tls_step(number: int, notes: Sequence[str], newline: str) -> str:
    lines = [
        f"{number}. Generate TLS certs (self-signed):",
        "",
        "   ```bash",
        "   mkdir -p certs && openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\",
        '     -keyout certs/server.key -out certs/server.crt -subj "/CN=localhost"',
        "   ```",
    ]
    for note in notes:
        lines.extend(["", f"   - {note}"])
    return newline.join(lines)


def build_compose_step(number: int, newline: str) -> str:
    lines = [
        f"{number}. Bring up the stack:",
        "",
        "   ```bash",
        "   docker compose up -d",
        "   ```",
    ]
    return newline.join(lines)


def build_verify_step(number: int, notes: Sequence[str], newline: str) -> str:
    lines = [
        f"{number}. Verify health:",
        "",
        "   ```bash",
        "   curl -k https://localhost:8000/health || curl -k https://localhost:8000/livez",
        "   ```",
    ]
    for note in notes:
        lines.extend(["", f"   - {note}"])
    lines.extend(["", f"   - {DOCS_LINE}"])
    return newline.join(lines)


def find_post_badges_position(text: str, newline: str) -> int:
    h1_match = re.search(r"^# .*$", text, re.MULTILINE)
    if not h1_match:
        return 0
    pos = h1_match.end()
    while pos < len(text):
        line_end = text.find(newline, pos)
        if line_end == -1:
            line = text[pos:]
            pos = len(text)
        else:
            line = text[pos:line_end]
        stripped = line.strip()
        if not stripped:
            pos = (line_end + len(newline)) if line_end != -1 else len(text)
            continue
        if stripped.startswith("![") or stripped.startswith("[![") or "img.shields.io" in stripped or stripped.startswith("<img"):
            pos = (line_end + len(newline)) if line_end != -1 else len(text)
            continue
        break
    return pos


if __name__ == "__main__":
    sys.exit(main())
