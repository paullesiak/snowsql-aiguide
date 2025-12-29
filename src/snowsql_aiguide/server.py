from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .index import load_index
from .skills import get_skill_content, list_skill_metadata


def build_server(index_dir: Path) -> FastMCP:
    mcp = FastMCP("snowsql-aiguide")
    doc_index = load_index(index_dir)
    doc_by_id = {doc.get("id"): doc for doc in doc_index.docs}

    @mcp.tool()  # type: ignore[untyped-decorator]
    def search_docs(query: str, k: int = 5, mode: str = "hybrid") -> list[dict[str, Any]]:
        """Search Snowflake docs with lexical/semantic/hybrid retrieval."""
        return doc_index.search(query=query, k=k, mode=mode)

    @mcp.tool()  # type: ignore[untyped-decorator]
    def get_doc(doc_id: str) -> dict[str, Any] | None:
        """Fetch a document chunk by id."""
        return doc_by_id.get(doc_id)

    @mcp.tool()  # type: ignore[untyped-decorator]
    def list_skills() -> list[dict[str, Any]]:
        """List available Snowflake best-practice skills."""
        return list_skill_metadata()

    @mcp.tool()  # type: ignore[untyped-decorator]
    def get_skill(name: str) -> dict[str, Any] | None:
        """Get a skill by name."""
        return get_skill_content(name)

    return mcp


def run(transport: str = "stdio", host: str | None = None, port: int | None = None) -> None:
    index_dir = Path(os.environ.get("SNOWSQL_AIGUIDE_INDEX_DIR", "data/index"))
    mcp = build_server(index_dir)
    try:
        if transport == "stdio":
            mcp.run()
        else:
            kwargs: dict[str, Any] = {}
            if host:
                kwargs["host"] = host
            if port:
                kwargs["port"] = port
            mcp.run(transport=transport, **kwargs)
    except TypeError:
        mcp.run()


if __name__ == "__main__":
    run()
