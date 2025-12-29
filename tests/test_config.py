from snowsql_aiguide.config import CrawlConfig, IndexConfig
from pathlib import Path

def test_crawl_config_defaults():
    config = CrawlConfig()
    assert "docs.snowflake.com" in config.allowed_domains
    assert config.max_pages == 5000
    assert config.max_concurrent == 20
    assert isinstance(config.seed_urls, list)
    assert len(config.seed_urls) > 0

def test_index_config_defaults():
    config = IndexConfig()
    assert config.docs_path == Path("data/docs.jsonl")
    assert config.index_dir == Path("data/index")
    assert config.embedding_provider == "sentence-transformers"
