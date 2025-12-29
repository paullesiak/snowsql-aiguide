from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from bs4 import BeautifulSoup, Tag

from .utils import normalize_whitespace


@dataclass
class ExtractedSection:
    heading: str
    breadcrumbs: list[str]
    text: str


HEADING_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4}
TEXT_TAGS = {"p", "li", "pre", "code"}


def _strip_unwanted(soup: BeautifulSoup) -> None:
    for tag in soup.find_all(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()


def _find_main(soup: BeautifulSoup) -> Tag | BeautifulSoup:
    for selector in ("main", "article"):
        main = soup.find(selector)
        if main:
            return main
    return soup.body or soup


def _extract_heading_text(tag: Tag | Any) -> str:
    return normalize_whitespace(tag.get_text(" ", strip=True))


def extract_sections(html: str) -> tuple[str, list[ExtractedSection]]:
    soup = BeautifulSoup(html, "lxml")
    _strip_unwanted(soup)
    main = _find_main(soup)

    title = ""
    if soup.title and soup.title.string:
        title = normalize_whitespace(soup.title.string)
    elif main.find("h1"):
        title = _extract_heading_text(main.find("h1"))

    sections: list[ExtractedSection] = []
    heading_stack: list[str] = []
    current_heading = title or "Snowflake Docs"
    current_text: list[str] = []

    def flush() -> None:
        if not current_text:
            return
        text = "\n".join(current_text).strip()
        if text:
            sections.append(
                ExtractedSection(
                    heading=current_heading,
                    breadcrumbs=heading_stack.copy() if heading_stack else [current_heading],
                    text=text,
                )
            )
        current_text.clear()

    for element in main.find_all(list(HEADING_TAGS.keys()) + list(TEXT_TAGS), recursive=True):
        name = element.name
        if name in HEADING_TAGS:
            flush()
            heading_text = _extract_heading_text(element)
            level = HEADING_TAGS[name]
            if heading_text:
                heading_stack = heading_stack[: level - 1]
                heading_stack.append(heading_text)
                current_heading = heading_text
            continue
        if name in TEXT_TAGS:
            text = normalize_whitespace(element.get_text(" ", strip=True))
            if text:
                current_text.append(text)

    flush()
    return title, sections


def chunk_sections(
    sections: Iterable[ExtractedSection],
    max_words: int = 400,
    min_words: int = 40,
) -> list[ExtractedSection]:
    chunks: list[ExtractedSection] = []
    for section in sections:
        words = section.text.split()
        if len(words) <= max_words:
            chunks.append(section)
            continue
        start = 0
        while start < len(words):
            end = min(start + max_words, len(words))
            chunk_text = " ".join(words[start:end]).strip()
            if chunk_text:
                chunks.append(
                    ExtractedSection(
                        heading=section.heading,
                        breadcrumbs=section.breadcrumbs,
                        text=chunk_text,
                    )
                )
            start = end

    merged: list[ExtractedSection] = []
    buffer_section: ExtractedSection | None = None
    for section in chunks:
        if buffer_section is None:
            buffer_section = section
            continue
        if len(buffer_section.text.split()) < min_words:
            combined = f"{buffer_section.text} {section.text}".strip()
            buffer_section = ExtractedSection(
                heading=section.heading,
                breadcrumbs=section.breadcrumbs,
                text=combined,
            )
        else:
            merged.append(buffer_section)
            buffer_section = section
    if buffer_section:
        merged.append(buffer_section)

    return merged
