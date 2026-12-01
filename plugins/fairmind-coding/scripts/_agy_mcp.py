"""Antigravity MCP config discovery helper for fairmind-coding.

Reads per-workspace Antigravity MCP configs (`.agents/mcp_config.json`,
`.agent/mcp_config.json`) before falling back to Claude Code's `~/.claude.json`.
Normalizes Antigravity's legacy `serverUrl` key to `url` so all downstream
Fairmind scripts work identically.

Privacy invariant (same as Claude Code): user-global `~/.gemini/config/mcp_config.json`
is NEVER used to arm a project; it is only inspected for diagnostics in
`fairmind_connect.py`.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

_FAIRMIND_NAME_RE = re.compile(r"^fairmind(?![a-z0-9])", re.IGNORECASE)


def _read_json(path: str) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _normalize_servers(servers: Any) -> dict[str, Any]:
    if not isinstance(servers, dict):
        return {}
    out: dict[str, Any] = {}
    for key, val in servers.items():
        if isinstance(val, dict):
            entry = dict(val)
            if "url" not in entry and isinstance(entry.get("serverUrl"), str):
                entry["url"] = entry["serverUrl"]
            out[key] = entry
        else:
            out[key] = val
    return out


def _candidate_workspace_files(cwd: str | None, toplevel: str | None) -> list[str]:
    roots: list[str] = []
    for base in (cwd, toplevel):
        if isinstance(base, str) and base.strip() and base not in roots:
            roots.append(base)
    paths: list[str] = []
    for root in roots:
        paths.append(os.path.join(root, ".agents", "mcp_config.json"))
        paths.append(os.path.join(root, ".agent", "mcp_config.json"))
    return paths


def antigravity_project_entry(cwd: str | None, toplevel: str | None) -> dict[str, Any] | None:
    """Return a Claude-shaped project entry `{"mcpServers": ...}` from an
    Antigravity workspace `mcp_config.json`, or None if none is present."""
    for path in _candidate_workspace_files(cwd, toplevel):
        data = _read_json(path)
        if not isinstance(data, dict):
            continue
        servers = data.get("mcpServers")
        if isinstance(servers, dict) and servers:
            return {
                "mcpServers": _normalize_servers(servers),
                "_agy_source": path,
            }
    return None


def antigravity_global_fairmind_keys() -> list[str]:
    """Fairmind-named keys in `~/.gemini/config/mcp_config.json` (diagnostics only)."""
    path = os.path.join(os.path.expanduser("~"), ".gemini", "config", "mcp_config.json")
    data = _read_json(path)
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict):
        return []
    return [k for k in servers if isinstance(k, str) and _FAIRMIND_NAME_RE.match(k)]
