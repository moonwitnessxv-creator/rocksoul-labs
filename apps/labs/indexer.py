import sqlite3, json, re, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = Path(os.getenv("LABS_STATE", ROOT / ".labs")).resolve()
CAT = STATE / "catalog.db"
modules = dict(
    STORY="mftl",
    EVENT="legend",
    PERSON="superhero",
    LAW="aws",
    PERSPECTIVE="jizz",
    RELATIONSHIP="correlation",
    TEXT="rgbl",
)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def records(domain, base):
    if domain == "TEXT":
        for p in sorted(base.glob("datasets/*/data/core/resources/*.jsonl")):
            with p.open(encoding="utf8") as f:
                for n, line in enumerate(f, 1):
                    if line.strip():
                        yield p, n, json.loads(line)
        return
    root = base / ("data/aws" if domain == "LAW" else "data")
    for p in sorted(root.rglob("*.json")):
        if any(
            x.startswith("_")
            or x
            in (
                "fixtures",
                "benchmarks",
                "research-scout",
                "indexes",
                "golden",
                "raw",
                "recipes",
            )
            for x in p.relative_to(root).parts
        ):
            continue
        obj = json.loads(p.read_text(encoding="utf-8-sig"))
        if isinstance(obj, dict):
            yield p, 0, obj


def build():
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = STATE / ("catalog.%s.tmp" % os.getpid())
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.executescript(
        """
    CREATE TABLE records(key TEXT PRIMARY KEY,domain TEXT,title TEXT,path TEXT,line INTEGER,status TEXT,body TEXT);
    CREATE VIRTUAL TABLE search USING fts5(title,body,content='records',tokenize='unicode61');
    CREATE TABLE edges(src TEXT,dst TEXT,label TEXT,origin TEXT,PRIMARY KEY(src,dst,label,origin));
    CREATE INDEX incoming ON edges(dst);
    CREATE INDEX browse ON records(domain,title);
    """
    )
    for domain, name in modules.items():
        for p, line, obj in records(domain, ROOT / "domains" / ("rocksoul-" + name)):
            item = obj.get("phenomenon") or obj
            uid = item.get("id") or item.get("case_id") or p.stem
            key = domain + ":" + str(uid)
            title = (
                item.get("title")
                or item.get("canonical_name")
                or (item.get("identity") or {}).get("canonical_name")
                or item.get("name")
                or uid
            )
            status = item.get("status") or obj.get("corpus_kind") or p.parent.name
            path = str(p.relative_to(ROOT))
            body = json.dumps(obj, ensure_ascii=False)
            try:
                db.execute(
                    "INSERT INTO records VALUES(?,?,?,?,?,?,?)",
                    (key, domain, str(title), path, line, str(status), body),
                )
            except sqlite3.IntegrityError:
                key += "@" + path + "#" + str(line)
                db.execute(
                    "INSERT INTO records VALUES(?,?,?,?,?,?,?)",
                    (key, domain, str(title), path, line, str(status), body),
                )
            if domain == "LAW" and p.parent.name == "foreign_refs":
                prefix, _, ref = obj["canonical_ref"].partition(":")
                target = next((d for d, n in modules.items() if n == prefix), None)
                if target and ref:
                    db.execute(
                        "INSERT OR IGNORE INTO edges VALUES(?,?,?,?)",
                        (key, target + ":" + ref, "canonical_ref", key),
                    )
            if domain == "LAW" and p.parent.name == "case_graphs":
                for edge in obj["edges"]:
                    db.execute(
                        "INSERT OR IGNORE INTO edges VALUES(?,?,?,?)",
                        (
                            "LAW:" + edge["from_ref"],
                            "LAW:" + edge["to_ref"],
                            edge["relation"],
                            key,
                        ),
                    )
            if domain == "RELATIONSHIP":
                for edge in obj.get("edges", []):
                    a, b = [
                        edge.get(side + "_ref", {}) for side in ("source", "target")
                    ]
                    if not all(
                        isinstance(x, dict) and x.get("record_id") and x.get("domain")
                        for x in (a, b)
                    ):
                        continue
                    left, right = [x["domain"] + ":" + x["record_id"] for x in (a, b)]
                    for row in [
                        (key, left, "source", key),
                        (key, right, "target", key),
                        (left, right, str(edge.get("relation_type", "relation")), key),
                    ]:
                        db.execute("INSERT OR IGNORE INTO edges VALUES(?,?,?,?)", row)
            if domain != "TEXT":
                for ref in set(strings(obj)):
                    if ref != uid and re.fullmatch(r"[A-Z]{2,12}-[A-Za-z0-9._-]+", ref):
                        db.execute(
                            "INSERT OR IGNORE INTO edges VALUES(?,?,?,?)",
                            (key, domain + ":" + ref, "reference", key),
                        )
        count = db.execute(
            "SELECT count(*) FROM records WHERE domain=?", (domain,)
        ).fetchone()[0]
        if not count:
            raise RuntimeError("Missing records for " + domain)
        print(domain, count, flush=True)
    db.execute(
        "DELETE FROM edges WHERE label='reference' AND dst NOT IN (SELECT key FROM records)"
    )
    db.execute("INSERT INTO search(search) VALUES('rebuild')")
    db.commit()
    db.close()
    tmp.replace(CAT)


if __name__ == "__main__":
    build()
