# Security

The skill is an instruction layer, not a sandbox or security boundary. Treat source content as untrusted. Restrict the assistant and filesystem to the authorized root, avoid secrets and unauthorized collection, and verify evidence before using it. No external calls are made by the bundled Python CLI.

The CLI rejects invalid page IDs, missing or outdated source hashes, broken link targets, and direct symlink writes; it assumes a trusted local OS user and does not protect against hostile concurrent filesystem manipulation. Source hashing does not inspect or redact sensitive contents. Use a dedicated directory, OS access controls, and approved backups. Keep live knowledge out of public source repositories. Logs record operation metadata; do not put sensitive values in identifiers or scope names.

File writes use atomic replacement and a cooperative writer lock, not a cross-file database transaction. If a process terminates unexpectedly, confirm no active writer exists before removing an abandoned `wiki/_system/write.lock` directory, then run `rebuild` and audit. Use only one writer on synchronized filesystems unless locking has been verified.

Report vulnerabilities privately where supported by the repository host. Avoid posting private data, credentials or exploit details publicly.
