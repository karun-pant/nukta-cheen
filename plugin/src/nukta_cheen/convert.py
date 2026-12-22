"""Convert a research-paper PDF into markdown."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from xberg import ExtractInput, ExtractionConfig, extract


def _run(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


async def _extract_markdown(path: Path) -> str:
    output = await extract(
        ExtractInput(uri=str(path)),
        ExtractionConfig(output_format="markdown"),
    )
    if not output.results:
        detail = ""
        if getattr(output, "errors", None):
            detail = f": {output.errors[0]}"
        raise ValueError(f"No text could be extracted from {path.name}{detail}")
    content = output.results[0].content
    text = content.strip() if isinstance(content, str) else str(content).strip()
    if not text:
        raise ValueError(f"No text could be extracted from {path.name}")
    return text + "\n"


def pdf_to_markdown(pdf_path: str | Path) -> str:
    path = Path(pdf_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a PDF file: {path}")
    return _run(_extract_markdown(path))
