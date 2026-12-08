# Agent Skills

A curated collection of modular, reusable [Agent Skills](https://agentskills.io) for AI coding and personal assistant agents (Antigravity, Claude Code, Cursor, Codex, and compatible runtimes).

## Available Skills

| Skill | Description | Path |
| :--- | :--- | :--- |
| **`find-flights`** | Multi-origin, flexible-date flight search workflow powered by Google Flights protobuf TFS queries. | [`.agents/skills/find-flights`](./.agents/skills/find-flights) |

## Installation

### Using the Skills CLI

```bash
npx skills add diasandredev/skills
```

To install a specific skill:

```bash
npx skills add diasandredev/skills --skill find-flights
```

### Manual Installation

Clone the repository and copy (or symlink) the desired skill folder into your agent's skills directory:

```bash
git clone https://github.com/diasandredev/skills.git

# Example: Project-level .agents directory
cp -r skills/.agents/skills/find-flights .agents/skills/find-flights

# Example: Global skills directory
cp -r skills/.agents/skills/find-flights ~/.agents/skills/find-flights
```

## Repository Structure

```text
skills/
├── .agents/
│   └── skills/
│       └── <skill-name>/
│           ├── SKILL.md          # Required: YAML frontmatter + agent workflow instructions
│           ├── scripts/          # Optional: executable helper scripts & dependencies
│           ├── references/       # Optional: extended documentation (loaded on demand)
│           └── assets/           # Optional: templates or static files
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines on authoring and structuring new skills.

## License

MIT — see [LICENSE](./LICENSE) for details.
