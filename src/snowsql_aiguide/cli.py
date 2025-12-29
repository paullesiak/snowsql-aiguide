from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .config import CrawlConfig, IndexConfig
from .index import build_index
from .ingest import crawl_docs
from .server import build_server


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="snowsql-aiguide")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="Crawl Snowflake docs and build docs.jsonl")
    ingest.add_argument("--output", default="data/docs.jsonl", help="Output JSONL path")
    ingest.add_argument("--max-pages", type=int, default=None, help="Max pages to crawl (0 = unlimited)")
    ingest.add_argument("--max-concurrent", type=int, default=None, help="Max concurrent requests (default 20)")
    ingest.add_argument("--rate-limit", action="store_true", help="Enable rate limiting between requests")
    ingest.add_argument(
        "--rate-limit-seconds", type=float, default=None, help="Seconds between requests when rate limiting"
    )
    ingest.add_argument("--timeout", type=float, default=None, help="HTTP timeout seconds")
    ingest.add_argument("--seed", action="append", help="Additional seed URL (repeatable)")
    ingest.add_argument("--no-resume", action="store_true", help="Disable resume; overwrite output")
    ingest.add_argument("--log-every", type=int, default=None, help="Log progress every N pages (0 = disable)")

    index = sub.add_parser("build-index", help="Build BM25 and vector index")
    index.add_argument("--docs", default="data/docs.jsonl", help="Docs JSONL path")
    index.add_argument("--index-dir", default="data/index", help="Index output directory")
    index.add_argument("--no-embeddings", action="store_true", help="Disable embeddings (BM25 only)")
    index.add_argument("--embedding-provider", default="sentence-transformers", help="Embedding provider")
    index.add_argument("--embedding-model", default="sentence-transformers/all-MiniLM-L6-v2")

    serve = sub.add_parser("serve", help="Run MCP server")
    serve.add_argument("--index-dir", default="data/index", help="Index directory")
    serve.add_argument("--transport", default="stdio", help="Transport (stdio or streamable_http)")
    serve.add_argument("--host", default=None, help="Host for HTTP transport")
    serve.add_argument("--port", default=None, type=int, help="Port for HTTP transport")

    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.command == "ingest":
        crawl_config = CrawlConfig()
        if args.max_pages is not None:
            crawl_config.max_pages = args.max_pages
        if args.max_concurrent is not None:
            crawl_config.max_concurrent = args.max_concurrent
        if args.rate_limit:
            crawl_config.rate_limit_enabled = True
        if args.rate_limit_seconds is not None:
            crawl_config.rate_limit_seconds = args.rate_limit_seconds
        if args.timeout is not None:
            crawl_config.timeout_seconds = args.timeout
        if args.seed:
            crawl_config.seed_urls.extend(args.seed)
        if args.no_resume:
            crawl_config.resume = False
        if args.log_every is not None:
            crawl_config.log_every_pages = args.log_every
        stats = crawl_docs(crawl_config, Path(args.output))
        print(
            f"Fetched {stats.pages_fetched} pages; wrote {stats.chunks_written} chunks "
            f"in {stats.elapsed():.1f}s ({stats.pages_per_second():.1f} pages/s)"
        )
        return

    if args.command == "build-index":
        embedding_provider = "none" if args.no_embeddings else args.embedding_provider
        index_config = IndexConfig(
            docs_path=Path(args.docs),
            index_dir=Path(args.index_dir),
            embedding_provider=embedding_provider,
            embedding_model=args.embedding_model,
        )
        build_index(index_config)
        print(f"Index written to {index_config.index_dir}")
        return

    if args.command == "serve":
        mcp = build_server(Path(args.index_dir))
        try:
            if args.transport == "stdio":
                mcp.run()
            else:
                kwargs: dict[str, Any] = {}
                if args.host:
                    kwargs["host"] = args.host
                if args.port:
                    kwargs["port"] = args.port
                mcp.run(transport=args.transport, **kwargs)
        except TypeError:
            mcp.run()
        return


if __name__ == "__main__":
    main()
