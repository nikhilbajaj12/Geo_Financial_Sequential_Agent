# ─────────────────────────────────────────────
# mcp_server.py
#
# Purpose : MCP server for Geo Intelligence Pipeline
# Connect : Cline / Claude Desktop via stdio
# ─────────────────────────────────────────────
import json
from mcp.server.fastmcp import FastMCP

from graph.pipeline import ETLPipeline
from state import get_initial_state
from services.db_service import db_service

# ── Build pipeline on startup ──
pipeline = ETLPipeline()
pipeline.build()

mcp = FastMCP("Geo Intelligence")


@mcp.tool()
async def analyze(query: str) -> str:
    """Analyze geopolitical and financial situation for a country.

    Args:
        query: Natural language question about a country (e.g. 'What is the economic situation of India?')
    """
    state  = get_initial_state(query)
    result = pipeline.run(state)

    parts = []
    if result.historical_background:
        parts.append(f"**Historical Background:**\n{result.historical_background}")
    if result.current_situation:
        parts.append(f"**Current Situation:**\n{result.current_situation}")
    if result.financial_summary:
        parts.append(f"**Financial Summary:**\n{result.financial_summary}")
    if result.summary:
        parts.append(f"**Summary:**\n{result.summary}")

    return "\n\n".join(parts) if parts else "No analysis available."


@mcp.tool()
async def refresh() -> str:
    """Force reload all 20 countries data into ChromaDB."""
    from data_loader import load_all_countries
    load_all_countries(force=True)
    return f"Refreshed. Total chunks in DB: {db_service.count()}"


@mcp.tool()
async def status() -> str:
    """Check ChromaDB status — chunk count and freshness."""
    return json.dumps({
        "db_chunks": db_service.count(),
        "db_fresh":  db_service.is_fresh(),
    })


if __name__ == "__main__":
    mcp.run(transport="stdio")
