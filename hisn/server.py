"""MCP v2 server exposing Hisn's three read-only tools."""

from __future__ import annotations

from mcp.server import MCPServer

from hisn.tools import (
    lookup_asset as _lookup_asset,
    related_alerts as _related_alerts,
)
from hisn.retrieval import search_runbooks as _search_runbooks

server = MCPServer("hisn-triage")

@server.tool()
def lookup_asset(host: str) -> dict:
    """Look up an asset by host name and return its owner, criticality and environment."""
    return _lookup_asset(host)

@server.tool()
def search_runbooks(query: str, k: int = 3) -> list[dict]:
    """Search SOC runbooks and return the best matching runbook results."""
    return _search_runbooks(query, k)

@server.tool()
def related_alerts(
    rule_id: str,
    agent: str,
    around: str,
    window_minutes: int = 60,
) -> dict:
    """Count matching alerts on the same agent in the inclusive preceding time window."""
    return _related_alerts(rule_id, agent, around, window_minutes)

if __name__ == "__main__":
    server.run()
