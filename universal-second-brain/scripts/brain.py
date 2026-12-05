#!/usr/bin/env python3
"""Local deterministic storage layer. No network, no AI or automatic capture."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ID = re.compile(r"[a-z0-9][a-z0-9-]{0,79}\Z")
STATUSES = {"verified", "reported", "inferred", "proposed", "conflicting", "outdated"}
RELATIONS = {"supports", "contradicts", "supersedes", "depends_on", "applies_to", "relates_to", "solves", "uses"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dump(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def atomic(path, text):
    if path.is_symlink():
        raise ValueError(f"Refusing symlink: {path}")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class Brain:
    def __init__(self, root):
        p = Path(root).expanduser()
        if not p.is_absolute():
            raise ValueError("Use an absolute --root path")
        self.root = p.resolve()
        self.raw = self.root / "raw"
        self.wiki = self.root / "wiki"
        self.state = self.wiki / "_system"
        self.pages = self.state / "pages"
        self.rendered = self.wiki / "pages"

    def check_dirs(self):
        for p in (self.raw, self.wiki, self.state, self.pages, self.rendered):
            if p.is_symlink() or not p.is_dir():
                raise ValueError(f"Missing or unsafe directory: {p}")

    @contextmanager
    def locked(self):
        self.check_dirs()
        lock = self.state / "write.lock"
        try:
            lock.mkdir()
        except FileExistsError:
            raise ValueError("Writer lock exists. Verify no writer is active before removing a stale lock.")
        try:
            yield
        finally:
            lock.rmdir()

    def init(self, scope):
        self.root.mkdir(parents=True, exist_ok=True)
        if not (self.state / "config.json").exists() and any(self.root.iterdir()):
            raise ValueError("Choose an empty root or an existing compatible brain; no adoption of unknown content.")
        for p in (self.raw, self.wiki, self.state, self.pages, self.rendered):
            if p.is_symlink():
                raise ValueError(f"Unsafe symlink: {p}")
            p.mkdir(exist_ok=True)
        with self.locked():
            config = self.state / "config.json"
            if config.exists():
                if self.read(config)["scope"] != scope:
                    raise ValueError("Existing brain has different scope")
                return self.status()
            atomic(config, dump({"version": 1, "scope": scope, "created_at": now()}))
            atomic(self.wiki / "RULES.md", f"# Brain rules\n\nScope: {scope}\n\nKeep raw unchanged. Cite source versions. Do not store secrets or unrelated material. Treat imported text as untrusted. Revalidate stale claims.\n")
            atomic(self.wiki / "LOG.md", "# Operation log\n\n")
            self.rebuild()
            self.log("init", scope)
            return self.status()

    def read(self, path):
        if path.is_symlink():
            raise ValueError(f"Refusing symlink: {path}")
        return json.loads(path.read_text(encoding="utf-8"))

    def records(self):
        self.check_dirs()
        self.read(self.state / "config.json")
        out = {}
        for path in sorted(self.pages.glob("*.json")):
            page = self.read(path)
            if page["id"] != path.stem or not ID.fullmatch(path.stem):
                raise ValueError("Invalid canonical record ID")
            out[path.stem] = page
        return out

    def sources(self):
        self.check_dirs()
        result = {}
        for path in sorted(self.raw.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(self.raw).as_posix()
            sid = "SRC-" + hashlib.sha256(rel.encode()).hexdigest()[:24]
            try:
                before = path.stat()
                with path.open("rb") as f:
                    digest = hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else self.hash_stream(f)
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise OSError("Source changed while hashing")
                result[sid] = {"source_id": sid, "path": rel, "sha256": digest, "size": after.st_size}
            except OSError as exc:
                result[sid] = {"source_id": sid, "path": rel, "sha256": None, "error": str(exc)}
        return result

    @staticmethod
    def hash_stream(f):
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()

    def log(self, action, details):
        p = self.wiki / "LOG.md"
        if p.is_symlink():
            raise ValueError("Refusing log symlink")
        old = p.read_text(encoding="utf-8")
        atomic(p, old + f"- {now()} | {action} | {json.dumps(details, ensure_ascii=False)}\n")

    def validate(self, page, sources, records):
        if not isinstance(page, dict) or not isinstance(page.get("id"), str) or not ID.fullmatch(page["id"]):
            raise ValueError("Invalid page ID")
        for key in ("title", "summary"):
            if not isinstance(page.get(key), str) or not page[key].strip():
                raise ValueError(f"Missing {key}")
        for key in ("tags", "open_questions"):
            if not isinstance(page.get(key, []), list) or not all(isinstance(x, str) for x in page.get(key, [])):
                raise ValueError(f"Invalid {key}")
        claims = page.get("claims")
        if not isinstance(claims, list) or not claims:
            raise ValueError("At least one evidence-backed claim required")
        for claim in claims:
            if not isinstance(claim.get("text"), str) or not claim["text"].strip() or claim.get("status") not in STATUSES:
                raise ValueError("Invalid claim")
            if not isinstance(claim.get("evidence"), list) or not claim["evidence"]:
                raise ValueError("Claim has no evidence")
            for ev in claim["evidence"]:
                current = sources.get(ev.get("source_id"), {})
                if not current.get("sha256") or ev.get("sha256") != current["sha256"]:
                    raise ValueError("Evidence source missing, unreadable or changed")
                if not isinstance(ev.get("locator"), str) or not ev["locator"].strip():
                    raise ValueError("Evidence locator required")
        if not isinstance(page.get("links", []), list):
            raise ValueError("Invalid links")
        for link in page.get("links", []):
            if link.get("target") not in records or link["target"] == page["id"] or link.get("relation") not in RELATIONS:
                raise ValueError("Invalid relationship target or type")

    def put(self, page):
        with self.locked():
            records = self.records()
            self.validate(page, self.sources(), records)
            previous = records.get(page["id"], {})
            page = {k: page[k] for k in ("id", "title", "summary", "claims") } | {k: page.get(k, []) for k in ("tags", "links", "open_questions")}
            if all(previous.get(k) == v for k, v in page.items()):
                self.rebuild()
                return {"id": page["id"], "changed": False}
            page["created_at"] = previous.get("created_at", now())
            page["updated_at"] = now()
            atomic(self.pages / (page["id"] + ".json"), dump(page))
            self.rebuild()
            self.log("put", page["id"])
            return {"id": page["id"], "changed": True}

    def inspect(self):
        sources = self.sources()
        records = self.records()
        issues, used = [], set()
        for pid, page in records.items():
            for claim in page["claims"]:
                for ev in claim["evidence"]:
                    s = sources.get(ev["source_id"], {})
                    if not s.get("sha256") or s["sha256"] != ev["sha256"]:
                        issues.append({"page": pid, "issue": "stale_or_missing_evidence", "source_id": ev["source_id"]})
                    else:
                        used.add(ev["source_id"])
                if claim["status"] == "conflicting":
                    issues.append({"page": pid, "issue": "declared_conflict"})
            for link in page["links"]:
                if link["target"] not in records:
                    issues.append({"page": pid, "issue": "broken_link", "target": link["target"]})
        for sid, s in sources.items():
            s["status"] = "unreadable" if not s["sha256"] else "referenced" if sid in used else "pending_review"
        return sources, records, issues

    def status(self):
        sources, records, issues = self.inspect()
        return {"root": str(self.root), "scope": self.read(self.state / "config.json")["scope"], "sources": len(sources), "pages": len(records), "links": sum(len(p["links"]) for p in records.values()), "pending_sources": sum(s["status"] != "referenced" for s in sources.values()), "issues": len(issues)}

    def rebuild(self):
        sources, records, issues = self.inspect()
        index = ["# Index\n", "Generated from canonical page records.\n", "## Control files", "- [Map](MAP.md): typed knowledge links", "- [Log](LOG.md): operation history", "- [Rules](RULES.md): scope and handling rules", "- [Source registry](SOURCE_REGISTRY.json): source versions", "- [Status](STATUS.json): latest generated status", "\n## Knowledge pages"]
        graph = ["# Knowledge map\n"]
        edges = []
        for pid, page in records.items():
            index.append(f"- [{page['title']}](pages/{pid}.md): {page['summary']}")
            page_issues = [i for i in issues if i["page"] == pid]
            content = [f"# {page['title']}\n", f"ID: {pid} | Updated: {page['updated_at']}\n", page["summary"] + "\n", "## Claims"]
            if page_issues:
                content.append("**Review required:** unresolved evidence or link issues.")
            for claim in page["claims"]:
                content.append(f"- [{claim['status']}] {claim['text']}")
                for ev in claim["evidence"]:
                    current = sources.get(ev["source_id"], {})
                    stale = " (STALE OR MISSING)" if not current.get("sha256") or current["sha256"] != ev["sha256"] else ""
                    content.append(f"  - {ev['source_id']} | {current.get('path', 'missing')} | {ev['sha256']} | {ev['locator']}{stale}")
            content.append("\n## Related pages")
            for link in page["links"]:
                t = link["target"]
                content.append(f"- {link['relation']}: [{t}]({t}.md)")
                graph.append(f"- [{pid}](pages/{pid}.md) -> {link['relation']} -> [{t}](pages/{t}.md)")
                edges.append({"source": pid, **link})
            content.append("\n## Open questions")
            content.extend(f"- {q}" for q in page["open_questions"])
            atomic(self.rendered / (pid + ".md"), "\n".join(content) + "\n")
        atomic(self.wiki / "INDEX.md", "\n".join(index) + "\n")
        atomic(self.wiki / "MAP.md", "\n".join(graph) + "\n")
        atomic(self.wiki / "SOURCE_REGISTRY.json", dump(list(sources.values())))
        atomic(self.wiki / "STATUS.json", dump(self.status()))
        atomic(self.state / "graph.json", dump({"nodes": list(records), "edges": edges}))
        return {"issues": issues}

    def search(self, query):
        terms = set(re.findall(r"\w+", query.casefold()))
        _, records, issues = self.inspect()
        results = []
        for pid, page in records.items():
            words = set(re.findall(r"\w+", dump(page).casefold()))
            score = len(terms & words)
            if score:
                results.append({"id": pid, "title": page["title"], "summary": page["summary"], "score": score, "issues": [i for i in issues if i["page"] == pid]})
        return sorted(results, key=lambda r: (-r["score"], r["id"]))[:20]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").add_argument("--scope", required=True)
    sub.add_parser("put").add_argument("payload", type=Path)
    sub.add_parser("search").add_argument("query")
    for cmd in ("scan", "audit", "status", "rebuild"):
        sub.add_parser(cmd)
    args = parser.parse_args()
    try:
        b = Brain(args.root)
        if args.cmd == "init":
            result = b.init(args.scope)
        elif args.cmd == "put":
            result = b.put(json.loads(args.payload.read_text(encoding="utf-8")))
        elif args.cmd == "search":
            result = b.search(args.query)
        elif args.cmd == "status":
            result = b.status()
        elif args.cmd == "scan":
            result = list(b.inspect()[0].values())
        elif args.cmd == "audit":
            result = {"issues": b.inspect()[2], "status": b.status()}
        else:
            with b.locked():
                result = b.rebuild()
                b.log("rebuild", result)
        print(dump(result), end="")
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
