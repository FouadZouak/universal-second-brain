# Installation

## Skill-capable assistants

Install the complete `universal-second-brain` directory (SKILL.md, agents, references and scripts). If your ChatGPT account supports skill uploads, import the provided `skill.zip` via its available skill interface. For Claude Code, use the supported user-level or project-level skill discovery directory, commonly `~/.claude/skills/` for user-wide installation. Verify your installed version and avoid overwriting existing configuration. No global configuration is modified automatically by this package.

Then ask: `Create a second brain for my current project. Use persistent storage, preserve my files, and start with the sources I explicitly provide.`

For a connected backend, authorize only the storage you want to use. The host must actually have writable connector access; a skill alone cannot grant permissions, read all conversations, install lifecycle hooks or run background tasks.

## Local CLI

Use Python 3.9 or later. Replace `/absolute/path/to/brain` with your desired persistent directory, outside the skill package and preferably outside source repositories. On Windows, use an absolute Windows path. The first initialization requires an empty directory or a compatible existing brain.

```sh
python universal-second-brain/scripts/brain.py --root /absolute/path/to/brain init --scope "My project"
python universal-second-brain/scripts/brain.py --root /absolute/path/to/brain scan
python universal-second-brain/scripts/brain.py --root /absolute/path/to/brain status
python universal-second-brain/scripts/brain.py --root /absolute/path/to/brain search "project decision"
python universal-second-brain/scripts/brain.py --root /absolute/path/to/brain audit
```

Place approved files in `raw/`. The assistant reads their contents, creates JSON page payloads according to `references/page-format.md`, and saves them using `put /path/to/page.json`. `scan` and `audit` are read-only; `rebuild` refreshes generated documents after source changes. `STATUS.json` reflects the last rebuild; `status` reads the current state. A referenced source is not necessarily fully processed. Revalidate stale evidence before relying on it.

## Continuity

Keep the root path in the host's persistent project or user instructions if supported and authorized. Confirm access from a fresh session. If only temporary storage exists, save and restore the complete brain snapshot. Keep private brains out of public Git repositories. Optional hooks or scheduling require separate host configuration and verification.
