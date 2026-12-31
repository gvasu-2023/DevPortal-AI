"""Heading-aware Markdown chunking for DevPortal AI RAG ingestion.

Token counting strategy:
    Uses a deterministic, dependency-free regex tokenizer:
    ``re.findall(r"\\w+|[^\\w\\s]", text)``.
    This count is reproducible across platforms without downloading model
    tokenizers and closely approximates subword/word token budgets for
    technical Markdown documentation.

Block atomicity:
    Fenced code blocks (``` or ~~~) and contiguous Markdown tables (pipe rows)
    are kept atomic whenever practical. If a single atomic block exceeds
    ``target_tokens``, it is emitted intact as its own chunk with
    ``oversized_atomic=True`` rather than splitting inside code or table syntax.
    Oversized plain-prose paragraphs are split deterministically at sentence
    boundaries, and finally by token slices if a single sentence still exceeds
    the target budget.
"""

from dataclasses import dataclass
import hashlib
import re

from app.rag.schemas import ChunkDraft


DEFAULT_TARGET_TOKENS = 400
CHUNKING_CONFIG_VERSION = "v1"
TOKEN_COUNT_STRATEGY = "regex_word_punct_v1"
TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", flags=re.UNICODE)
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_PATTERN = re.compile(r"^(`{3,}|~{3,})")
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[.!?])\s+")


def build_chunking_config_id(
    target_tokens: int = DEFAULT_TARGET_TOKENS,
    version: str = CHUNKING_CONFIG_VERSION,
) -> str:
    """Return a deterministic identifier for a chunking configuration."""
    if isinstance(target_tokens, bool) or not isinstance(target_tokens, int) or target_tokens <= 0:
        raise ValueError("target_tokens must be a positive integer.")
    clean_version = (version or "").strip()
    if not clean_version:
        raise ValueError("version must be a non-empty string.")
    return f"{clean_version}:target={target_tokens}:{TOKEN_COUNT_STRATEGY}"


@dataclass(frozen=True)
class _MarkdownBlock:
    kind: str  # "prose", "code", "table"
    section_heading: str
    section_path: str
    text: str


def count_tokens(text: str) -> int:
    """Return a deterministic regex-based token count."""
    if not text:
        return 0
    return len(TOKEN_PATTERN.findall(text))


def compute_chunk_hash(text: str) -> str:
    """Return SHA-256 hex digest of LF-normalized chunk text."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _is_table_line(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|") and len(stripped) >= 2


def parse_markdown_blocks(markdown_body: str) -> list[_MarkdownBlock]:
    """Parse Markdown into heading-scoped atomic blocks."""
    normalized = markdown_body.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    heading_stack: list[tuple[int, str]] = []
    blocks: list[_MarkdownBlock] = []

    i = 0
    n = len(lines)

    def current_section() -> tuple[str, str]:
        if not heading_stack:
            return "", ""
        return heading_stack[-1][1], " > ".join(h for _, h in heading_stack)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block (atomic)
        fence_match = FENCE_PATTERN.match(stripped)
        if fence_match:
            fence_char = fence_match.group(1)[0]
            fence_len = len(fence_match.group(1))
            code_lines = [line]
            i += 1
            while i < n:
                code_lines.append(lines[i])
                close_stripped = lines[i].strip()
                if (
                    close_stripped.startswith(fence_char * fence_len)
                    and set(close_stripped) == {fence_char}
                ):
                    i += 1
                    break
                i += 1
            heading, path = current_section()
            blocks.append(
                _MarkdownBlock(
                    kind="code",
                    section_heading=heading,
                    section_path=path,
                    text="\n".join(code_lines).strip(),
                )
            )
            continue

        # Heading updates the section hierarchy
        heading_match = HEADING_PATTERN.match(stripped)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title))
            i += 1
            continue

        # Markdown table (atomic)
        if _is_table_line(line):
            table_lines = [line]
            i += 1
            while i < n and _is_table_line(lines[i]):
                table_lines.append(lines[i])
                i += 1
            heading, path = current_section()
            blocks.append(
                _MarkdownBlock(
                    kind="table",
                    section_heading=heading,
                    section_path=path,
                    text="\n".join(table_lines).strip(),
                )
            )
            continue

        # Prose paragraph / list block
        para_lines = [line]
        i += 1
        while i < n:
            next_line = lines[i]
            next_stripped = next_line.strip()
            if (
                not next_stripped
                or FENCE_PATTERN.match(next_stripped)
                or HEADING_PATTERN.match(next_stripped)
                or _is_table_line(next_line)
            ):
                break
            para_lines.append(next_line)
            i += 1

        text = "\n".join(para_lines).strip()
        if text:
            heading, path = current_section()
            blocks.append(
                _MarkdownBlock(
                    kind="prose",
                    section_heading=heading,
                    section_path=path,
                    text=text,
                )
            )

    return blocks


def _split_oversized_prose(text: str, target_tokens: int) -> list[str]:
    """Split oversized prose deterministically by sentence, then by tokens."""
    if count_tokens(text) <= target_tokens:
        return [text]

    sentences = [s.strip() for s in SENTENCE_SPLIT_PATTERN.split(text) if s.strip()]
    if len(sentences) <= 1:
        words = text.split()
        parts: list[str] = []
        current: list[str] = []
        for word in words:
            candidate = " ".join([*current, word])
            if current and count_tokens(candidate) > target_tokens:
                parts.append(" ".join(current))
                current = [word]
            else:
                current.append(word)
        if current:
            parts.append(" ".join(current))
        return [p for p in parts if p.strip()]

    parts = []
    current_sentences: list[str] = []
    for sentence in sentences:
        if count_tokens(sentence) > target_tokens:
            if current_sentences:
                parts.append(" ".join(current_sentences))
                current_sentences = []
            parts.extend(_split_oversized_prose(sentence, target_tokens))
            continue

        candidate = " ".join([*current_sentences, sentence])
        if current_sentences and count_tokens(candidate) > target_tokens:
            parts.append(" ".join(current_sentences))
            current_sentences = [sentence]
        else:
            current_sentences.append(sentence)

    if current_sentences:
        parts.append(" ".join(current_sentences))

    return [p for p in parts if p.strip()]


def chunk_markdown(
    markdown_body: str,
    target_tokens: int = DEFAULT_TARGET_TOKENS,
) -> list[ChunkDraft]:
    """Split a Markdown document body into deterministic heading-aware chunks."""
    if target_tokens <= 0:
        raise ValueError("target_tokens must be a positive integer.")

    blocks = parse_markdown_blocks(markdown_body)
    if not blocks:
        return []

    drafts: list[ChunkDraft] = []
    current_heading = blocks[0].section_heading
    current_path = blocks[0].section_path
    current_parts: list[str] = []
    current_tokens = 0

    def flush() -> None:
        nonlocal current_parts, current_tokens
        if not current_parts:
            return
        combined = "\n\n".join(current_parts).strip()
        if not combined:
            current_parts = []
            current_tokens = 0
            return
        drafts.append(
            ChunkDraft(
                chunk_index=len(drafts),
                section_heading=current_heading,
                section_path=current_path,
                text=combined,
                token_count=count_tokens(combined),
                chunk_hash=compute_chunk_hash(combined),
                oversized_atomic=False,
            )
        )
        current_parts = []
        current_tokens = 0

    for block in blocks:
        if not block.text.strip():
            continue

        # Flush when entering a new heading section.
        if (
            block.section_path != current_path
            or block.section_heading != current_heading
        ):
            flush()
            current_heading = block.section_heading
            current_path = block.section_path

        block_tokens = count_tokens(block.text)

        # Oversized atomic block (code block or table): keep intact in its own chunk.
        if block.kind in {"code", "table"} and block_tokens > target_tokens:
            flush()
            drafts.append(
                ChunkDraft(
                    chunk_index=len(drafts),
                    section_heading=block.section_heading,
                    section_path=block.section_path,
                    text=block.text,
                    token_count=block_tokens,
                    chunk_hash=compute_chunk_hash(block.text),
                    oversized_atomic=True,
                )
            )
            continue

        # Oversized prose block: split deterministically.
        if block.kind == "prose" and block_tokens > target_tokens:
            flush()
            for piece in _split_oversized_prose(block.text, target_tokens):
                piece_tokens = count_tokens(piece)
                if current_parts and current_tokens + piece_tokens > target_tokens:
                    flush()
                current_parts.append(piece)
                current_tokens += piece_tokens
            continue

        # Normal block: pack into current chunk while respecting target_tokens.
        if current_parts and current_tokens + block_tokens > target_tokens:
            flush()

        current_parts.append(block.text)
        current_tokens += block_tokens

    flush()
    return drafts
