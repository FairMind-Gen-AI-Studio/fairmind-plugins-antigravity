# Fairmind Coding — Antigravity Runtime Notes

This plugin was adapted from the Fairmind Claude Code plugin bundle.

## Tool Mapping

When a skill or agent instruction references a Claude Code tool name, map it to Antigravity's equivalent:
- `Bash` -> `run_command`
- `Read` -> `read_file`
- `Write` -> `write_file`
- `Edit` / `MultiEdit` -> `edit_file`
- `Task` -> `invoke_subagent`
- `AskUserQuestion` -> `ask_question`
- `WebSearch` -> `search_web`

## Plugin Scripts

References to `<PLUGIN_ROOT>/scripts/...` resolve to the `scripts/` directory at the root of this plugin (two directories above any `skills/<name>/SKILL.md` file).

## Lifecycle Hooks

- Active natively via root `hooks.json` (bridged by `hooks/agy-hook-bridge.py`): `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`.
- Claude-only events not emitted by Antigravity (`SubagentStart`, `SubagentStop`, `UserPromptExpansion`, `PostToolBatch`, `SessionEnd`) do not fire automatically; when delegating subagents in Fairmind workflows, include `.fairmind/active-context.json` context in the subagent brief and verify journal compliance explicitly.

## Fairmind MCP Configuration

- For per-project Fairmind MCP discovery in Antigravity (used by `/fairmind-connect` and hooks), place your Fairmind server entry in `<repo>/.agents/mcp_config.json` (and add `.agents/mcp_config.json` to `.git/info/exclude` or `.gitignore` so the bearer token is never committed).
- Global entries in `~/.gemini/config/mcp_config.json` are intentionally ignored for per-project arming.
