# Omni-Agent

Mobile AI agent workspace for Minis. 25 CLI commands, 21 dev subcommands, 27 MCP tools.

## Quick Start

```bash
# Run directly
python3 /var/minis/skills/cycle-agent/omni.py <command>

# Or install alias (one time)
alias omni="python3 /var/minis/skills/cycle-agent/omni.py"
```

## Project Structure

```
/var/minis/
├── skills/cycle-agent/          # Main codebase
│   ├── omni.py                  # CLI (3590+ lines, 25 commands)
│   ├── mcp_server.py            # MCP server (27 tools)
│   ├── dev.py                   # Dev toolchain (21 subcommands)
│   ├── computer_use.py          # Android device control
│   ├── shell.py                 # Interactive shell
│   ├── tool.py                  # System tools
│   ├── healthcheck.py           # Health check
│   ├── kb-retrieve.py           # Knowledge retrieval
│   ├── build-index.py           # External index builder
│   ├── capability-scanner.py    # Capability scanning
│   ├── hooks/                   # Hook system (5 events)
│   │   ├── hooks.py             # Rule engine
│   │   ├── hooks.json           # Hook configuration
│   │   ├── handlers/            # Event handlers
│   │   └── rules/               # Security rules (.md)
│   ├── templates/               # Data analysis templates
│   ├── tests/                   # 58 unit tests
│   └── external/                # 51 reference agent prompts
└── knowledge/                   # Knowledge base
```

## Key Commands

| Category | Command | Description |
|---|---|---|
| Image | `gen-image` | 23 params, 14 styles, enhance, retry |
| Video | `gen-video` | Async polling, frame alignment |
| Project | `scaffold` | 6 domains |
| Project | `exec` | Auto analysis |
| Project | `projects` | Table/JSON/stats |
| Review | `inspect` | Code review (MD+HTML) |
| Search | `search` / `exsearch` | Dual search |
| Device | `cu` | 9 subcommands |
| System | `tool` | 12 system tools |
| Dev | `dev` | 21 subcommands |
| MCP | `mcp` | 27 tools server |
| Shell | `shell` | Interactive with tab completion |
| Config | `config` | System configuration overview |
| Doctor | `doctor` | Health diagnostics |
| Update | `upgrade` | Git pull update |

## MCP

Start MCP server at any time:

```bash
python3 /var/minis/skills/cycle-agent/mcp_server.py          # stdio
python3 /var/minis/skills/cycle-agent/mcp_server.py --port 8080  # HTTP
```

27 tools including image generation, video, device control, code review, project management.

## Commands Directory

Commands in `.claude/commands/` can be used as slash commands.
