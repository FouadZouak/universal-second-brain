# Universal Second Brain

**Drop your sources. Build knowledge. Keep your AI context.**

A portable, open-source AI skill that initializes and maintains a source-linked second brain for any authorized project or knowledge domain. Designed for skill-capable assistants such as ChatGPT and Claude Code. Local storage tools are included; connected-storage operation uses the host's authorized tools.

## Why this exists

AI conversations often end with useful decisions, lessons and knowledge scattered across chats, files and repositories. A second brain turns authorized sources into a compact, linked wiki that can be retrieved and maintained over time. It is not a chat-history collector, an automatic background agent, or a vector database.

## Quick start

1. Install the [skill directory](universal-second-brain/) in a compatible host using its supported skill mechanism. See [INSTALL.md](INSTALL.md).
2. Ask: **"Create a second brain for this project. Use persistent storage and process the sources I provide."**
3. Drop files into `raw/` or explicitly authorize relevant source imports. Ask the assistant to ingest or maintain the brain.

The assistant selects an authorized storage location, initializes the structure, reads available sources, synthesizes knowledge and verifies writes. If no persistent location is available, it returns a portable snapshot instead. Future sessions require access to the same storage and the appropriate skill or instructions.

```mermaid
flowchart LR
    A[Authorized sources] --> B[RAW: original evidence]
    B --> C[AI synthesis and validation]
    C --> D[WIKI: linked knowledge]
    D --> E[Index and map]
    D --> F[Activity log and registry]
    E --> G[Relevant task context]
```

## What gets created

```text
second-brain/
  raw/                      # original evidence, unchanged
  wiki/
    INDEX.md                # page inventory
    MAP.md                  # typed knowledge relationships
    LOG.md                  # operation history
    RULES.md                # scope and handling rules
    SOURCE_REGISTRY.json    # source identities and versions
    STATUS.json             # latest generated status snapshot
    pages/                  # readable knowledge pages
    _system/                # canonical records and machine-readable graph
```

Connected storage uses equivalent native files; the local implementation uses Markdown and JSON. No database, external API, API key or paid service is required for the local storage layer.

## Modes

| Mode | Purpose |
|---|---|
| INIT | Set up or reuse the brain and begin authorized ingestion |
| INGEST | Process new and changed sources |
| ASK | Retrieve evidence and answer without writes |
| CAPTURE | Record a durable note, decision or lesson on request |
| AUDIT | Identify stale sources, broken links and knowledge gaps |

## Implementation status

| Feature | Status |
|---|---|
| Local bootstrap, source fingerprinting, page validation | Implemented and unit-tested |
| Keyword retrieval, typed links, index/map generation | Implemented and unit-tested |
| Versioned source citations and stale evidence detection | Implemented and unit-tested |
| Read-only retrieval, writer lock, atomic individual file writes | Implemented and unit-tested |
| AI synthesis, semantic contradiction review | Skill-guided; host/model dependent |
| Connected storage | Documented workflow; requires actual host access and validation |
| Global hooks / background schedules | Optional host integration; not installed by this release |
| Embeddings, Hybrid RAG, GraphRAG, MCP server | Planned, not implemented |

## Local tests

Python 3.9+ (standard library only):

```sh
python universal-second-brain/scripts/test_brain.py
```

Ten deterministic tests cover initialization, page upsert/idempotency, retrieval, stale/removed evidence, links, unsafe IDs, missing evidence, read-only behavior, lock exclusion, declared conflicts and index reconstruction. They do not measure AI accuracy or cross-platform integration success. See [host acceptance cases](universal-second-brain/references/evals.md).

## Security and privacy

Keep separate brains for separate privacy boundaries. Do not publish user-generated brains, credentials, client material or private chat logs. The assistant must use authorized sources only. The local CLI does not itself detect every secret or verify semantic truth; review AI-authored payloads and use operating-system permissions. Individual file writes are atomic, but a multi-file rebuild is not a database transaction. If interrupted, verify the writer lock is stale and rebuild from canonical records. Do not run simultaneous writers across a sync service without proven locking. See [SECURITY.md](SECURITY.md).

## Roadmap

- Tested host adapters and session continuity.
- Source extraction adapters and deterministic acceptance harnesses.
- Optional local FTS/vector retrieval, knowledge graph traversal and MCP interface.
- Transaction journal and recovery improvements.
- Permission-aware multi-user storage and reproducible evaluations.

These are development goals, not shipped features.

## License

[MIT](LICENSE). Contributions welcome. This is an independent project, not endorsed by any AI platform.
