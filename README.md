# Fairmind Plugins for Antigravity

Public Antigravity plugin bundle for Fairmind, shipping two independent plugins:

- **`plugins/fairmind-coding`** — Fairmind coding workflow (role-based agents, skills, converted commands, executed loop-mode gate, and bridged lifecycle hooks).
- **`plugins/fairmind-design`** — Design and accessibility toolkit (Figma design verification, design-token analysis, Code Connect generation, and WCAG 2.1 AA accessibility auditors).

## Installation

### Option 1 — Desktop App / Local Install (Recommended)

Clone the repository and run the installer to copy the plugins into `~/.gemini/config/plugins/`:

```bash
git clone https://github.com/FairMind-Gen-AI-Studio/fairmind-plugins-antigravity.git
cd fairmind-plugins-antigravity
./install.sh                  # installs both plugins globally
# or install only one:
./install.sh fairmind-coding
# or install into a single workspace (.agents/plugins/):
./install.sh --workspace /path/to/your/repo
```

### Option 2 — Load Directly via `plugins.json` (Easy `git pull` updates)

Clone the repository once (for example into `~/fairmind-plugins-antigravity`) and register its `plugins/` folder in `~/.gemini/config/plugins.json` (or `.agents/plugins.json` in your project):

```json
{
  "entries": [
    { "path": "~/fairmind-plugins-antigravity/plugins" }
  ]
}
```

### Option 3 — Antigravity CLI (`agy`)

```bash
git clone https://github.com/FairMind-Gen-AI-Studio/fairmind-plugins-antigravity.git
agy plugin install ./fairmind-plugins-antigravity/plugins/fairmind-coding
agy plugin install ./fairmind-plugins-antigravity/plugins/fairmind-design
```

## Updating

```bash
cd fairmind-plugins-antigravity && git pull
./install.sh   # skip this line if you use Option 2 (plugins.json)
```

## License

MIT — see [LICENSE](LICENSE).
