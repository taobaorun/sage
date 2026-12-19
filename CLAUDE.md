# sage-skills

A curated collection of engineering skills for AI coding agents.

## Project Structure

```
skills/       → Core skills (SKILL.md per directory)
agents/       → Reusable agent personas
hooks/        → Session lifecycle hooks
.claude/commands/ → Slash commands
references/   → Supplementary reference material
docs/         → Setup guides
```

## Skills

- **product-launch-video** — Directs, renders and reviews product launch films and feature reveals. Use for launch video concepts, motion, sound, edits, or learning from production references.
- **interactive-book** — Builds and refines browser-based pop-up teaching books with physical page turns, interactive models, progressive reading, and material guidance. Use for book-shaped interactive experiences; not ordinary PDF/EPUB conversion.
- **teacher** — Interactive mastery-based teaching. Use when the user wants to deeply understand code, PRs, bug fixes, or technical topics.
- **html-artifact** — Single-file HTML artifact generation with a professional design system. Use for specs, reports, prototypes, and any deliverable meant for human consumption.
- **marktext** — Opens a local Markdown document in MarkText, including when its file path is supplied by recent conversation context.
- **illustration** — Plans, generates, and edits 16:9 Chinese article illustrations featuring the recurring AD character.

## Conventions

- Every skill lives in `skills/<name>/SKILL.md`
- YAML frontmatter with `name` and `description` fields
- Description starts with what the skill does, followed by trigger conditions ("Use when...")
- References are in `references/`, not inside skill directories (unless skill-specific)
- Supporting files only created when content exceeds 100 lines
