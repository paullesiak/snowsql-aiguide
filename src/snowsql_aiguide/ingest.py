from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from .config import CrawlConfig
from .extract import chunk_sections, extract_sections
from .utils import normalize_url, stable_hash


@dataclass
class CrawlStats:
    pages_fetched: int = 0
    pages_skipped: int = 0
    chunks_written: int = 0
    pages_total: int = 0
    start_time: float = field(default_factory=time.time)

    def elapsed(self) -> float:
        return time.time() - self.start_time

    def pages_per_second(self) -> float:
        elapsed = self.elapsed()
        return self.pages_fetched / elapsed if elapsed > 0 else 0.0


def _is_allowed(url: str, config: CrawlConfig) -> bool:
    parsed = urlparse(url)
    if parsed.netloc and parsed.netloc not in config.allowed_domains:
        return False
    if not parsed.path.startswith(config.allowed_prefixes):
        return False
    return all(not (pattern and re.search(pattern, parsed.path)) for pattern in config.exclude_patterns)


def _load_robots(domain: str) -> RobotFileParser | None:
    robots = RobotFileParser()
    robots.set_url(f"https://{domain}/robots.txt")
    try:
        robots.read()
    except Exception:
        return None
    return robots


def _load_state(state_path: Path) -> tuple[set[str], set[str], list[str]]:
    if not state_path.exists():
        return set(), set(), []
    data = json.loads(state_path.read_text(encoding="utf-8"))
    visited = set(data.get("visited", []))
    seen_hashes = set(data.get("seen_hashes", []))
    queue = list(data.get("queue", []))
    return visited, seen_hashes, queue


def _save_state(state_path: Path, visited: set[str], seen_hashes: set[str], queue: list[str]) -> None:
    state = {
        "visited": sorted(visited),
        "seen_hashes": sorted(seen_hashes),
        "queue": queue,
    }
    state_path.write_text(json.dumps(state, ensure_ascii=True), encoding="utf-8")


def _load_existing_docs(output_path: Path) -> tuple[set[str], set[str]]:
    visited: set[str] = set()
    seen_hashes: set[str] = set()
    if not output_path.exists():
        return visited, seen_hashes
    with output_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            url = record.get("url")
            text = record.get("text", "")
            if url:
                visited.add(url)
            if text:
                seen_hashes.add(stable_hash(text))
    return visited, seen_hashes


def _rebuild_queue_from_cache(visited: set[str], config: CrawlConfig) -> list[str]:
    queue: list[str] = []
    queued: set[str] = set()
    if not config.cache_dir.exists():
        return queue
    for url in visited:
        cache_path = config.cache_dir / f"{stable_hash(url)}.html"
        if not cache_path.exists():
            continue
        try:
            html = cache_path.read_text(encoding="utf-8")
        except Exception:
            continue
        for link in _extract_links(url, html):
            if link in visited or link in queued:
                continue
            if _is_allowed(link, config):
                queue.append(link)
                queued.add(link)
    return queue


def _extract_links(base_url: str, html: str) -> Iterable[str]:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith("#"):
            continue
        absolute = urljoin(base_url, href)
        yield normalize_url(absolute)


def _extract_updated_at(html: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        if name in {"last-modified", "article:modified_time", "doc:last_modified", "date"}:
            content = meta.get("content")
            if isinstance(content, str):
                return content
            if isinstance(content, list) and content:
                 return str(content[0])
    return None


def _extract_edition_tags(text: str) -> list[str]:
    lowered = text.lower()
    tags = []
    if "enterprise edition" in lowered:
        tags.append("enterprise")
    if "business critical" in lowered:
        tags.append("business-critical")
    if "government" in lowered:
        tags.append("government")
    if "standard edition" in lowered:
        tags.append("standard")
    return sorted(set(tags))


@dataclass
class FetchResult:
    url: str
    html: str | None
    from_cache: bool
    error: str | None = None


async def _fetch_url(
    client: httpx.AsyncClient,
    url: str,
    config: CrawlConfig,
    semaphore: asyncio.Semaphore,
    rate_limiter: asyncio.Lock | None,
) -> FetchResult:
    cache_path = config.cache_dir / f"{stable_hash(url)}.html"

    if cache_path.exists():
        try:
            html = cache_path.read_text(encoding="utf-8")
            return FetchResult(url=url, html=html, from_cache=True)
        except Exception:
            pass

    async with semaphore:
        if rate_limiter and config.rate_limit_enabled:
            async with rate_limiter:
                await asyncio.sleep(config.rate_limit_seconds)

        try:
            response = await client.get(url)
            if response.status_code != 200:
                return FetchResult(url=url, html=None, from_cache=False, error=f"status {response.status_code}")

            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                return FetchResult(url=url, html=None, from_cache=False, error="not html")

            html = response.text
            cache_path.write_text(html, encoding="utf-8")
            return FetchResult(url=url, html=html, from_cache=False)

        except Exception as e:
            return FetchResult(url=url, html=None, from_cache=False, error=str(e))


@dataclass
class ProcessedPage:
    url: str
    records: list[dict[str, Any]]
    content_hashes: list[str]
    links: list[str]


def _process_page(url: str, html: str) -> ProcessedPage:
    """Extract chunks and links from a page. Thread-safe, no shared state."""
    title, sections = extract_sections(html)
    sections = chunk_sections(sections)
    updated_at = _extract_updated_at(html)

    records: list[dict[str, Any]] = []
    content_hashes = []
    for section_index, section in enumerate(sections):
        content_hash = stable_hash(section.text)
        chunk_id = stable_hash(f"{url}:{section.heading}:{section_index}")
        edition_tags = _extract_edition_tags(section.text)
        record = {
            "id": chunk_id,
            "url": url,
            "title": title,
            "section": section.heading,
            "breadcrumbs": section.breadcrumbs,
            "text": section.text,
            "edition_tags": edition_tags,
            "updated_at": updated_at,
            "source": "snowflake-docs",
            "_content_hash": content_hash,
        }
        records.append(record)
        content_hashes.append(content_hash)

    links = list(_extract_links(url, html))
    return ProcessedPage(url=url, records=records, content_hashes=content_hashes, links=links)


async def _crawl_async(config: CrawlConfig, output_path: Path) -> CrawlStats:
    config.cache_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    state_path = output_path.with_suffix(".state.json")

    robots = _load_robots("docs.snowflake.com")

    queue: list[str] = []
    visited: set[str] = set()
    seen_hashes: set[str] = set()

    if config.resume:
        if state_path.exists():
            visited, seen_hashes, queue = _load_state(state_path)
        elif output_path.exists():
            visited, seen_hashes = _load_existing_docs(output_path)
            queue = _rebuild_queue_from_cache(visited, config)
            if queue:
                print(f"[crawl] rebuilt queue from cache: {len(queue)} urls")

    for url in [normalize_url(url) for url in config.seed_urls]:
        if url not in visited and url not in queue:
            queue.append(url)

    stats = CrawlStats()
    queued: set[str] = set(queue)

    if config.resume and output_path.exists():
        mode = "a"
    else:
        mode = "w"
        if state_path.exists():
            state_path.unlink()

    semaphore = asyncio.Semaphore(config.max_concurrent)
    rate_limiter = asyncio.Lock() if config.rate_limit_enabled else None
    loop = asyncio.get_event_loop()

    async with httpx.AsyncClient(
        headers={"User-Agent": config.user_agent},
        timeout=config.timeout_seconds,
        follow_redirects=True,
    ) as client:
        with (
            output_path.open(mode, encoding="utf-8") as out,
            ThreadPoolExecutor(max_workers=config.max_concurrent) as executor,
        ):
            while queue and (config.max_pages == 0 or stats.pages_fetched < config.max_pages):
                remaining = config.max_pages - stats.pages_fetched if config.max_pages > 0 else len(queue)
                batch_size = min(config.max_concurrent * 2, len(queue), remaining)
                batch_urls: list[str] = []

                while len(batch_urls) < batch_size and queue:
                    url = queue.pop(0)
                    queued.discard(url)

                    if url in visited:
                        continue

                    if not _is_allowed(url, config):
                        stats.pages_skipped += 1
                        continue

                    if robots and not robots.can_fetch(config.user_agent, url):
                        stats.pages_skipped += 1
                        continue

                    visited.add(url)
                    batch_urls.append(url)

                if not batch_urls:
                    continue

                fetch_tasks = [_fetch_url(client, url, config, semaphore, rate_limiter) for url in batch_urls]
                fetch_results = await asyncio.gather(*fetch_tasks)

                valid_results = [(r.url, r.html) for r in fetch_results if r.html is not None]
                stats.pages_skipped += len(fetch_results) - len(valid_results)

                if not valid_results:
                    continue

                process_tasks = [
                    loop.run_in_executor(executor, _process_page, url, html) for url, html in valid_results
                ]
                processed_pages = await asyncio.gather(*process_tasks)

                for page in processed_pages:
                    for record, content_hash in zip(page.records, page.content_hashes, strict=True):
                        if content_hash in seen_hashes:
                            continue
                        seen_hashes.add(content_hash)
                        del record["_content_hash"]
                        out.write(json.dumps(record, ensure_ascii=True) + "\n")
                        stats.chunks_written += 1

                    stats.pages_fetched += 1
                    stats.pages_total = len(visited)

                    for link in page.links:
                        if link not in visited and link not in queued and _is_allowed(link, config):
                            queue.append(link)
                            queued.add(link)

                if config.log_every_pages and stats.pages_fetched % config.log_every_pages == 0:
                    print(
                        f"[crawl] pages={stats.pages_fetched} "
                        f"visited={stats.pages_total} chunks={stats.chunks_written} "
                        f"queue={len(queue)} skipped={stats.pages_skipped} "
                        f"rate={stats.pages_per_second():.1f}/s"
                    )
                    _save_state(state_path, visited, seen_hashes, queue)

    _save_state(state_path, visited, seen_hashes, queue)
    return stats


def crawl_docs(config: CrawlConfig, output_path: Path) -> CrawlStats:
    """Crawl Snowflake docs concurrently and write chunks to output_path."""
    return asyncio.run(_crawl_async(config, output_path))
