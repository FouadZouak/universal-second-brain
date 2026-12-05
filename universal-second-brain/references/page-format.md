# Local page payload

Store the JSON input outside raw unless it is intended as original evidence. `put` validates the page ID, sources and link targets; links cannot target the same page. Use `scan` to get source versions. Create one or more claims, each with at least one source locator. Claims are authored by the AI, not independently verified by the script. Use a status of verified only when the available evidence justifies it.

```json
{
  "id": "project-overview",
  "title": "Project overview",
  "summary": "A short synthesis of the current project.",
  "tags": ["project"],
  "claims": [
    {"text": "The pilot is planned for June.", "status": "reported", "evidence": [{"source_id": "SRC-...", "sha256": "<64-character hash from scan>", "locator": "Meeting notes, paragraph 2"}]}
  ],
  "links": [{"target": "launch-plan", "relation": "relates_to"}],
  "open_questions": ["Has the pilot date been approved?"]
}
```

Omit links until the target exists; update the page afterward. Local source identity is derived from the relative raw path; renames are treated as a removed source and a new source. The stored claim hash is immutable until the AI revalidates evidence and resubmits the page. Rebuildable Markdown pages and index/map are derived from JSON page records. Do not edit them by hand. `audit` flags removed or changed sources and invalid links, but does not independently verify semantic truth or detect every contradiction. Resolve conflicting claims in the AI review step.
