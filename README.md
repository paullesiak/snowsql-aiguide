# SnowSQL AI Guide

Snowflake SQL documentation ingester and MCP server.

## Quick start
- Ingest docs: `snowsql-aiguide ingest --max-pages 200`
- Build index: `snowsql-aiguide build-index`
- Serve MCP: `snowsql-aiguide serve`

## Running directly from GitHub
You can install and run the tool directly from the repository without manually cloning it:

1. **Install via uv tool**:
   ```bash
   uv tool install git+https://github.com/paullesiak/snowsql-aiguide
   # Or with embeddings support:
   uv tool install "snowsql-aiguide[embeddings] @ git+https://github.com/paullesiak/snowsql-aiguide"
   ```

2. **Run setup commands** (run these in a directory where you want the data to be stored):
   ```bash
   snowsql-aiguide ingest --max-pages 200
   snowsql-aiguide build-index
   ```

3. **Configure MCP Client**:
   Use `snowsql-aiguide` as the command. Ensure the `cwd` (current working directory) in your MCP config points to the directory where you ran the setup steps (so it can find `data/index`).

## Notes
- Data artifacts are written under `data/` by default.
- Semantic search is optional; install extras with `uv pip install -e .[embeddings]`.
- To build a full hybrid index (BM25 + embeddings):
  - `uv pip install -e .[embeddings]`
  - `uv run snowsql-aiguide build-index --embedding-provider sentence-transformers --embedding-model sentence-transformers/all-MiniLM-L6-v2`
- Use `--max-pages 0` to crawl until the frontier is exhausted.
- Incremental runs reuse `data/docs.jsonl` and `data/docs.state.json` by default; use `--no-resume` to start fresh.
- If the state file is missing but cached HTML exists, the crawler will rebuild the pending queue from cache.

## Hybrid search (BM25 + embeddings)
Hybrid search blends two signals:
- **BM25 (lexical)**: exact-term matching; fast and strong for technical keywords.
- **Embeddings (semantic)**: meaning-based matching; better for paraphrases and vague queries.

When embeddings are available, `search_docs` defaults to `mode="hybrid"` and blends both signals. You can force modes with:
- `mode="lexical"` for keyword-only
- `mode="semantic"` for embedding-only
- `mode="hybrid"` for blended ranking

## MCP configuration examples

To use this server with MCP clients (like Claude Code, Gemini CLI, etc.), we recommend using `uv run` to execute the server within its managed environment.

**Prerequisites:**
1. Clone the repository.
2. Install dependencies:
   - Standard: `uv pip install -e .`
   - Hybrid Search (Embeddings): `uv pip install -e .[embeddings]`
3. Build the index (required before serving):
   - Standard: `uv run snowsql-aiguide build-index`
   - Hybrid: `uv run snowsql-aiguide build-index --embedding-provider sentence-transformers ...` (see Notes)

**Configuration details:**
- **Command**: Use `uv` as the executable.
- **Args**: Use `["run", "snowsql-aiguide", "serve", "--index-dir", "/ABSOLUTE/PATH/TO/data/index"]`.
- **Custom Data Directory**: The `--index-dir` argument must point to the absolute path where you built the index.

### Codex (`config.toml`)
```toml
[mcp_servers.snowsql_aiguide]
command = "uv"
args = ["run", "snowsql-aiguide", "serve", "--index-dir", "/Users/paul/snowsql-aiguide/data/index"]
cwd = "/Users/paul/snowsql-aiguide"
```

### Claude Code (`mcpServers` JSON)
```json
{
  "mcpServers": {
    "snowsql_aiguide": {
      "command": "uv",
      "args": ["run", "snowsql-aiguide", "serve", "--index-dir", "/Users/paul/snowsql-aiguide/data/index"],
      "cwd": "/Users/paul/snowsql-aiguide"
    }
  }
}
```

### Gemini CLI
```json
{
  "mcpServers": {
    "snowsql-aiguide": {
      "command": "uv",
      "args": [
        "run",
        "snowsql-aiguide",
        "serve",
        "--index-dir",
        "/Users/paul/snowsql-aiguide/data/index"
      ]
    }
  }
}
```

### Direct from GitHub (via `uvx`)
You can also run the server without a local checkout by using `uvx`. You must still provide a path to a valid index directory built previously.

```json
{
  "mcpServers": {
    "snowsql-aiguide": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/paullesiak/snowsql-aiguide",
        "snowsql-aiguide",
        "serve",
        "--index-dir",
        "/Users/paul/snowsql-data/index"
      ]
    }
  }
}
```
