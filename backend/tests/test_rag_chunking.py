from app.rag.chunking import chunk_markdown, count_tokens


def test_empty_and_whitespace_documents_produce_no_chunks() -> None:
    assert chunk_markdown("") == []
    assert chunk_markdown("   \n\n\t  ") == []


def test_heading_hierarchy_and_nested_sections_preserved() -> None:
    md = """# Platform Overview

Intro paragraph about DevPortal AI.

## Architecture

Details about backend and database.

### SQLite Storage

Uses SQLite with FTS5 for lexical search.
"""
    chunks = chunk_markdown(md, target_tokens=15)
    assert len(chunks) >= 3
    paths = [c.section_path for c in chunks]
    assert "Platform Overview" in paths
    assert "Platform Overview > Architecture" in paths
    assert "Platform Overview > Architecture > SQLite Storage" in paths


def test_fenced_code_block_kept_atomic_even_when_oversized() -> None:
    code_lines = "\n".join(f"value_{i} = {i}" for i in range(60))
    md = f"""# Code Example

Intro text.

```python
{code_lines}
```

Outro text.
"""
    chunks = chunk_markdown(md, target_tokens=40)
    code_chunks = [c for c in chunks if "```python" in c.text]
    assert len(code_chunks) == 1
    assert code_chunks[0].oversized_atomic is True
    assert code_chunks[0].text.startswith("```python")
    assert code_chunks[0].text.endswith("```")


def test_markdown_table_kept_atomic_even_when_oversized() -> None:
    rows = "\n".join(f"| col_a_{i} | col_b_{i} | col_c_{i} |" for i in range(25))
    md = f"""# Table Section

| A | B | C |
|---|---|---|
{rows}
"""
    chunks = chunk_markdown(md, target_tokens=30)
    assert len(chunks) == 1
    assert chunks[0].oversized_atomic is True
    assert "| A | B | C |" in chunks[0].text
    assert "| col_a_24 | col_b_24 | col_c_24 |" in chunks[0].text


def test_long_prose_paragraph_splits_deterministically() -> None:
    sentences = [
        f"Sentence number {i} describes developer onboarding workflow steps cleanly."
        for i in range(40)
    ]
    md = "# Long Section\n\n" + " ".join(sentences)

    first = chunk_markdown(md, target_tokens=80)
    second = chunk_markdown(md, target_tokens=80)

    assert len(first) > 1
    assert first == second
    assert all(c.text.strip() for c in first)
    assert all(c.token_count == count_tokens(c.text) for c in first)
    assert [c.chunk_index for c in first] == list(range(len(first)))
