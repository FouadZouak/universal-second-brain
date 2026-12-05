# Storage and host integration

Choose the least complex verified backend. Do not invent connectors or credentials.

| Backend | Approach |
|---|---|
| Local persistent filesystem | Run the bundled CLI with an explicit root. Preserve the root between sessions. |
| Connected Drive or equivalent | Use authorized folder/list/create/read/update actions. Verify actual support before writing. |
| Temporary sandbox only | Build a portable snapshot and return it. The user must save it and reattach or restore it in another session. |

For connected storage, create or reuse raw and wiki folders under the authorized root. Use native files if required. Maintain INDEX (every page and link), MAP (typed relationships), LOG (append-only run IDs, timestamps, actions, outcomes), RULES (scope, workflow and privacy), SOURCE_REGISTRY (provider ID, original link, revision, status), and STATUS (verified counts, pending items). Keep original source files unchanged; use existing links if copying is not supported or not authorized. Before a write read current state; use conditional updates when supported, verify afterward, and record partial failures. No blind retry of uncertain mutations. If storage has no concurrency controls, serialize writers or disclose that concurrent operation is unsupported. The local CLI is not a Drive API client.

## Session continuity

With permission, add a short instruction to the applicable persistent host or project instructions: "For relevant tasks, use the second brain at [verified location]. Read INDEX and RULES first, retrieve relevant evidence, and capture durable changes only within the authorized scope. Do not alter raw originals or save secrets. Report failed persistence." Do not overwrite existing instructions. For a local coding host, install the skill in its supported skill discovery location and verify retrieval from a fresh session. For ChatGPT, use the available project/skill and connected storage interface; a skill alone does not install a global lifecycle hook. Never assume the skill sees other chats or that file uploads persist.

Optional scheduling: configure a real authorized recurring job or supported file-change trigger only if available. Ingestion must be idempotent and must not send messages, change external records, or change sharing settings. Verify the first actual run. Until then label scheduled execution configured, not proven. If no scheduler is available, offer explicit INGEST on demand.
