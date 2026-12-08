# Contributing to Agent Skills

Each skill lives in its own directory under `.agents/skills/<skill-name>/`.

## Skill Directory Layout

```text
.agents/skills/<skill-name>/
├── SKILL.md          # Required: metadata frontmatter + concise workflow instructions
├── scripts/          # Optional: deterministic helper scripts + requirements/manifests
├── references/       # Optional: detailed reference docs loaded on demand
└── assets/           # Optional: templates or static resources
```

## Authoring Guidelines

1. **Naming**: Use lowercase kebab-case for the directory name and the `name` field in `SKILL.md` frontmatter (they must match).
2. **Frontmatter**: Every `SKILL.md` must start with valid YAML frontmatter containing `name` and a clear, third-person `description` explaining both **what** the skill does and **when** an agent should activate it.
3. **Progressive Disclosure**: Keep `SKILL.md` focused on the workflow and decision logic. Move bulky lookup tables, CLI flag references, or schemas into `references/` and link to them with relative paths.
4. **Agent-Friendly Scripts**:
   - Scripts must run non-interactively (never block on stdin prompts).
   - Support structured output (e.g., JSON to stdout) so agents can parse results reliably.
   - Resolve relative imports/paths from the script's own directory so it can be invoked from any working directory.
5. **Language**: Write all skills, documentation, scripts, and comments in English.
