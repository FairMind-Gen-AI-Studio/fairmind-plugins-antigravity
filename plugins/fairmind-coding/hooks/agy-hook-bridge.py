#!/usr/bin/env python3
"""Antigravity <-> Claude Code hook bridge for fairmind-coding.

Translates Antigravity's camelCase hook stdin/stdout JSON contract into the
Claude Code snake_case JSON + exit-code contract expected by the existing
fairmind-coding hook scripts, and translates their results back to Antigravity.

Usage:
    python3 ./hooks/agy-hook-bridge.py [--if-cmd-regex REGEX] <event> <script> [args...]

Supported events:
    SessionStart, PreToolUse, PostToolUse, Stop
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

TOOL_NAME_MAP = {
    "write_file": "Write",
    "edit_file": "Edit",
    "run_command": "Bash",
    "read_file": "Read",
    "invoke_subagent": "Task",
    "ask_question": "AskUserQuestion",
    "search_web": "WebSearch",
}


def _read_stdin_json() -> dict[str, Any]:
    if sys.stdin.isatty():
        return {}
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _resolve_workspace_cwd(payload: dict[str, Any]) -> str:
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        return cwd
    workspaces = payload.get("workspacePaths")
    if isinstance(workspaces, list) and workspaces:
        first = workspaces[0]
        if isinstance(first, str) and first.strip():
            return first
    return os.getcwd()


def _extract_command_line(args: dict[str, Any]) -> str:
    for key in ("CommandLine", "commandLine", "command"):
        val = args.get(key)
        if isinstance(val, str):
            return val
    return ""


def _normalize_tool_input(args: Any) -> dict[str, Any]:
    if not isinstance(args, dict):
        return {}
    normalized = dict(args)

    # Path -> file_path (Write / Edit / Read)
    if "file_path" not in normalized:
        for key in ("Path", "path", "filePath"):
            if isinstance(normalized.get(key), str):
                normalized["file_path"] = normalized[key]
                break

    # CommandLine -> command (Bash)
    if "command" not in normalized:
        cmd = _extract_command_line(normalized)
        if cmd:
            normalized["command"] = cmd

    # Content -> content (Write)
    if "content" not in normalized and isinstance(normalized.get("Content"), str):
        normalized["content"] = normalized["Content"]

    # Prompt -> prompt (Task / subagent)
    if "prompt" not in normalized and isinstance(normalized.get("Prompt"), str):
        normalized["prompt"] = normalized["Prompt"]

    return normalized


def build_claude_payload(event: str, payload: dict[str, Any], workspace_cwd: str) -> dict[str, Any]:
    claude: dict[str, Any] = {
        "session_id": str(payload.get("conversationId") or ""),
        "cwd": workspace_cwd,
        "transcript_path": str(payload.get("transcriptPath") or ""),
        "hook_event_name": event,
    }

    if event in ("PreToolUse", "PostToolUse"):
        tool_call = payload.get("toolCall") or {}
        if not isinstance(tool_call, dict):
            tool_call = {}
        raw_name = str(tool_call.get("name") or "")
        claude["tool_name"] = TOOL_NAME_MAP.get(raw_name, raw_name)
        claude["tool_use_id"] = str(tool_call.get("id") or "")
        claude["tool_input"] = _normalize_tool_input(tool_call.get("args"))
        if event == "PostToolUse" and "error" in payload:
            claude["error"] = payload["error"]
    elif event == "Stop":
        claude["stop_hook_active"] = bool(payload.get("continuationActive", False))
        if "terminationReason" in payload:
            claude["termination_reason"] = payload["terminationReason"]

    return claude


def _parse_json_lenient(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        # Some hooks may emit leading lines; try the last JSON object line.
        for line in reversed(stripped.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    continue
    return None


def translate_result(event: str, returncode: int, stdout: str, stderr: str) -> dict[str, Any]:
    parsed = _parse_json_lenient(stdout)

    if event == "SessionStart":
        steps: list[dict[str, Any]] = []
        if parsed:
            sys_msg = parsed.get("systemMessage")
            if isinstance(sys_msg, str) and sys_msg.strip():
                steps.append({"systemMessage": {"systemMessage": sys_msg}})
            hso = parsed.get("hookSpecificOutput")
            if isinstance(hso, dict):
                add_ctx = hso.get("additionalContext")
                if isinstance(add_ctx, str) and add_ctx.strip():
                    steps.append({"systemMessage": {"systemMessage": add_ctx}})
        return {"injectSteps": steps} if steps else {}

    if event == "PreToolUse":
        if returncode == 2:
            reason = stderr.strip() or stdout.strip() or "Blocked by Fairmind PreToolUse hook."
            return {"decision": "deny", "reason": reason}
        if parsed:
            hso = parsed.get("hookSpecificOutput")
            if isinstance(hso, dict):
                perm = str(hso.get("permissionDecision") or "").lower()
                reason = str(hso.get("permissionDecisionReason") or parsed.get("reason") or "")
                if perm in ("deny", "block"):
                    return {"decision": "deny", "reason": reason or "Denied by Fairmind hook."}
                if perm in ("ask", "force_ask"):
                    return {"decision": perm, "reason": reason or "Confirmation requested by Fairmind hook."}
                if perm == "allow":
                    return {"decision": "allow"}
            dec = str(parsed.get("decision") or "").lower()
            reason = str(parsed.get("reason") or parsed.get("systemMessage") or "")
            if dec in ("deny", "block"):
                return {"decision": "deny", "reason": reason or "Denied by Fairmind hook."}
            if dec in ("ask", "force_ask"):
                return {"decision": dec, "reason": reason or "Confirmation requested by Fairmind hook."}
        return {"decision": "allow"}

    if event == "PostToolUse":
        return {}

    if event == "Stop":
        if returncode == 2:
            parts = [p for p in (stderr.strip(), stdout.strip()) if p]
            reason = "\n".join(parts) or "Loop gate checks did not pass; continue iterating."
            return {"decision": "continue", "reason": reason}
        if parsed:
            dec = str(parsed.get("decision") or "").lower()
            if dec in ("block", "continue"):
                reason = str(parsed.get("reason") or parsed.get("systemMessage") or "")
                return {"decision": "continue", "reason": reason}
        return {"decision": "allow"}

    return {}


def _default_noop(event: str) -> dict[str, Any]:
    if event in ("PreToolUse", "Stop"):
        return {"decision": "allow"}
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--if-cmd-regex", default="")
    parser.add_argument("event")
    parser.add_argument("script")
    parser.add_argument("script_args", nargs=argparse.REMAINDER)
    ns = parser.parse_args(argv)

    event = ns.event
    payload = _read_stdin_json()

    if ns.if_cmd_regex:
        tool_call = payload.get("toolCall") or {}
        args = tool_call.get("args") if isinstance(tool_call, dict) else {}
        cmd = _extract_command_line(args if isinstance(args, dict) else {})
        if not re.search(ns.if_cmd_regex, cmd):
            print(json.dumps(_default_noop(event)))
            return 0

    plugin_root = Path(os.environ.get("PLUGIN_ROOT") or Path(__file__).resolve().parents[1])
    target_script = (plugin_root / ns.script).resolve()
    if not target_script.is_file():
        print(json.dumps(_default_noop(event)))
        return 0

    workspace_cwd = _resolve_workspace_cwd(payload)
    run_cwd = workspace_cwd if os.path.isdir(workspace_cwd) else str(plugin_root)

    env = dict(os.environ)
    env["CLAUDE_PLUGIN_ROOT"] = str(plugin_root)
    env["CLAUDE_PROJECT_DIR"] = workspace_cwd

    claude_payload = build_claude_payload(event, payload, workspace_cwd)
    cmd = [str(target_script), *ns.script_args]

    try:
        proc = subprocess.run(
            cmd,
            input=json.dumps(claude_payload),
            text=True,
            capture_output=True,
            cwd=run_cwd,
            env=env,
        )
    except OSError:
        print(json.dumps(_default_noop(event)))
        return 0

    result = translate_result(event, proc.returncode, proc.stdout, proc.stderr)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
