from snowsql_aiguide.utils import normalize_url, tokenize


def test_normalize_url_strips_fragment_and_tracking():
    url = "https://docs.snowflake.com/en/sql-reference/sql/merge?utm_source=test#section"
    assert normalize_url(url) == "https://docs.snowflake.com/en/sql-reference/sql/merge"


def test_tokenize_basic():
    text = "MERGE INTO table_name USING source_table"
    tokens = tokenize(text)
    assert "merge" in tokens
    assert "table_name" in tokens
