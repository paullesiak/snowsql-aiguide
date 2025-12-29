from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_SEED_URLS = [
    "https://docs.snowflake.com/en/user-guide/table-considerations",
    "https://docs.snowflake.com/en/guides-overview-performance",
    "https://docs.snowflake.com/en/guides-overview-queries",
    "https://docs.snowflake.com/en/guides-overview-loading-data",
    "https://docs.snowflake.com/en/user-guide/data-load-considerations",
    "https://docs.snowflake.com/en/user-guide/data-load-considerations-load",
    "https://docs.snowflake.com/en/user-guide/data-load-transform",
    "https://docs.snowflake.com/en/user-guide/data-unload-considerations",
    "https://docs.snowflake.com/en/user-guide/tables-temp-transient",
    "https://docs.snowflake.com/en/user-guide/tables-clustering-micropartitions",
    "https://docs.snowflake.com/en/user-guide/tables-clustering-keys",
    "https://docs.snowflake.com/en/user-guide/tables-micro-partitions",
    "https://docs.snowflake.com/en/user-guide/views-materialized",
    "https://docs.snowflake.com/en/user-guide/dynamic-tables-about",
    "https://docs.snowflake.com/en/user-guide/dynamic-tables-create",
    "https://docs.snowflake.com/en/user-guide/dynamic-tables-manage",
    "https://docs.snowflake.com/en/user-guide/dynamic-table-performance-guide",
    "https://docs.snowflake.com/en/user-guide/warehouses-considerations",
    "https://docs.snowflake.com/en/user-guide/search-optimization-service",
    "https://docs.snowflake.com/en/sql-reference/transactions",
    "https://docs.snowflake.com/en/sql-reference/sql/merge",
    "https://docs.snowflake.com/en/sql-reference/sql/insert",
    "https://docs.snowflake.com/en/sql-reference/sql/insert-multi-table",
    "https://docs.snowflake.com/en/sql-reference/sql/update",
    "https://docs.snowflake.com/en/sql-reference/sql/delete",
    "https://docs.snowflake.com/en/sql-reference/sql/explain",
    "https://docs.snowflake.com/en/sql-reference/sql/copy-into-table",
    "https://docs.snowflake.com/en/sql-reference/sql/copy-into-location",
    "https://docs.snowflake.com/en/sql-reference/functions/system$clustering_information",
    "https://docs.snowflake.com/en/sql-reference-commands",
    "https://docs.snowflake.com/en/sql-reference/functions",
    "https://docs.snowflake.com/en/sql-reference-data-types",
    "https://docs.snowflake.com/en/sql-reference",
]

DEFAULT_EXCLUDE_PATTERNS = [
    r"/user-guide/ui-",
    r"/user-guide/ui/",
    r"/snowsight",
    r"/performance-explorer",
    r"/user-guide/ui-snowsight",
    r"/user-guide/ui-query",
    r"/snowpipe",
    r"/iceberg",
    r"/release-notes",
]


@dataclass
class CrawlConfig:
    seed_urls: list[str] = field(default_factory=lambda: DEFAULT_SEED_URLS.copy())
    allowed_domains: set[str] = field(default_factory=lambda: {"docs.snowflake.com"})
    allowed_prefixes: tuple[str, ...] = ("/en/",)
    exclude_patterns: list[str] = field(default_factory=lambda: DEFAULT_EXCLUDE_PATTERNS.copy())
    max_pages: int = 5000
    max_concurrent: int = 20
    rate_limit_enabled: bool = False
    rate_limit_seconds: float = 0.5
    timeout_seconds: float = 20.0
    user_agent: str = "snowsql-aiguide/0.1"
    cache_dir: Path = Path("data/cache")
    resume: bool = True
    log_every_pages: int = 50


@dataclass
class IndexConfig:
    docs_path: Path = Path("data/docs.jsonl")
    index_dir: Path = Path("data/index")
    embedding_provider: str = "sentence-transformers"  # none | sentence-transformers
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass
class SkillConfig:
    skills_dir: Path = Path(__file__).resolve().parent / "skills"
