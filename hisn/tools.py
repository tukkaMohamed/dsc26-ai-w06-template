"""Python tools used by the Hisn triage agent and MCP server."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from hisn.retrieval import search_runbooks

DATA_DIR = Path(__file__).resolve().parent / "data"
_ASSETS_PATH = DATA_DIR / "assets.json"
_ALERTS_PATH = DATA_DIR / "alerts.jsonl"

def _load_assets() -> list[dict]:
    with _ASSETS_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        # Accept either a list or a host-keyed mapping without changing output fields.
        return [
            ({"host": host, **value} if isinstance(value, dict) else {"host": host})
            for host, value in data.items()
        ]
    return data

def _load_alerts() -> list[dict]:
    alerts = []
    with _ALERTS_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                alerts.append(json.loads(line))
    return alerts

def lookup_asset(host: str) -> dict:
    """Return the known asset's owner, criticality and environment, or an unknown-host result."""
    normalized = host.strip().casefold() if isinstance(host, str) else ""
    for asset in _load_assets():
        asset_host = str(asset.get("host", "")).strip()
        if asset_host.casefold() == normalized:
            result = dict(asset)
            result["known"] = True
            return result
    return {"host": host, "known": False}

def _parse_timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("around must be an ISO timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)

def related_alerts(
    rule_id: str,
    agent: str,
    around: str,
    window_minutes: int = 60,
) -> dict:
    """Count same-rule alerts on the same agent in the inclusive preceding time window."""
    if isinstance(window_minutes, bool) or not isinstance(window_minutes, int):
        raise ValueError("window_minutes must be an integer from 1 to 1440")
    if not 1 <= window_minutes <= 1440:
        raise ValueError("window_minutes must be from 1 to 1440")

    end = _parse_timestamp(around)
    start = end - timedelta(minutes=window_minutes)
    matched = []
    for alert in _load_alerts():
        if str(alert.get("rule", {}).get("id", "")) != str(rule_id):
            continue
        if str(alert.get("agent", {}).get("name", "")).casefold() != str(agent).casefold():
            continue
        try:
            timestamp = _parse_timestamp(alert.get("timestamp", ""))
        except (TypeError, ValueError):
            continue
        if start <= timestamp <= end:
            matched.append(alert.get("id"))
    return {"count": len(matched), "alert_ids": matched}

TOOLS = {
    "lookup_asset": lookup_asset,
    "search_runbooks": search_runbooks,
    "related_alerts": related_alerts,
}

TOOL_SCHEMAS = [
    {
        "name": "lookup_asset",
        "description": "Look up an asset by host name and return its owner, criticality and environment.",
        "input_schema": {
            "type": "object",
            "properties": {"host": {"type": "string"}},
            "required": ["host"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_runbooks",
        "description": "Search the SOC runbooks and return the best matching runbook IDs, titles, snippets and scores.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "k": {"type": "integer"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "related_alerts",
        "description": "Count alerts with the same rule ID and agent in the inclusive time window before an ISO timestamp.",
        "input_schema": {
            "type": "object",
            "properties": {
                "rule_id": {"type": "string"},
                "agent": {"type": "string"},
                "around": {"type": "string"},
                "window_minutes": {"type": "integer"},
            },
            "required": ["rule_id", "agent", "around"],
            "additionalProperties": False,
        },
    },
]

__all__ = ["lookup_asset", "related_alerts", "search_runbooks", "TOOLS", "TOOL_SCHEMAS"]
