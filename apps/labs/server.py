import hashlib
import os, sqlite3, re, json, secrets
from flask import Flask, request, g, abort, send_from_directory
from indexer import STATE, CAT, build

from werkzeug.security import check_password_hash
from accounts import initialize

initialize()
from pathlib import Path

snapshot = Path(__file__).with_name("analysis.json")
analysis = json.loads(snapshot.read_text()) if snapshot.exists() else {}
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 16384
users = {role: os.getenv("LABS_" + role.upper(), "") for role in ("reader", "reviewer")}
if (
    len(users["reviewer"]) < 16
    or users["reader"]
    and (len(users["reader"]) < 16 or users["reader"] == users["reviewer"])
):
    raise RuntimeError("Use distinct passwords of at least 16 characters")
if not CAT.exists():
    build()
with sqlite3.connect(STATE / "reviews.db") as conn:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, record TEXT,actor TEXT, decision TEXT,note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)"""
    )
    if "source_hash" not in {
        row[1] for row in conn.execute("PRAGMA table_info(audit)")
    }:
        try:
            conn.execute("ALTER TABLE audit ADD COLUMN source_hash TEXT")
        except sqlite3.OperationalError as error:
            if "duplicate column" not in str(error):
                raise
    conn.execute("CREATE INDEX IF NOT EXISTS history ON audit(record,id)")
conn.close()


@app.before_request
def auth():
    if request.path == "/health":
        return
    a = request.authorization
    g.db = sqlite3.connect(STATE / "reviews.db", timeout=10)
    g.db.row_factory = sqlite3.Row
    username = a.username if a and a.type == "basic" else None
    row = g.db.execute(
        "SELECT role,secret FROM accounts WHERE name=?", (username,)
    ).fetchone()
    role = None
    if row and check_password_hash(row["secret"], a.password or ""):
        role = row["role"]
    elif username in users and users[username] and os.getenv("LABS_SHARED", "1") == "1":
        if secrets.compare_digest(
            users[username].encode(), (a.password or "").encode()
        ):
            role = username
    if not role:
        return (
            "Login required",
            401,
            {"WWW-Authenticate": 'Basic realm="Rocksoul", charset="UTF-8"'},
        )
    g.role = role
    g.actor = username
    g.db.execute("ATTACH DATABASE ? AS catalog", (str(CAT),))


@app.teardown_request
def close(error):
    if "db" in g:
        g.db.close()


@app.after_request
def headers(response):
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://raw.githubusercontent.com; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


@app.get("/health")
def health():
    return {"ready": CAT.exists()}, 200 if CAT.exists() else 503


@app.get("/")
@app.get("/<asset>")
def ui(asset="index.html"):
    if asset == "logo-mark.svg":
        return send_from_directory(
            Path(__file__).resolve().parents[2]
            / "packages/rocksoul-assets/moonwitness/brand",
            asset,
        )
    if asset not in ("index.html", "labs.css", "labs.js"):
        from services import surface
        return surface(asset)
    return send_from_directory(app.root_path, asset)


def rows(sql, args=()):
    return [dict(x) for x in g.db.execute(sql, args)]


@app.get("/api/domains")
def domains():
    return {
        "actor": g.actor,
        "role": g.role,
        "counts": rows("SELECT domain,count(*) total FROM records GROUP BY domain"),
    }


@app.get("/api/search")
def search():
    domain = request.args.get("domain", "")
    terms = re.findall(r"\w+", request.args.get("q", "")[:150])[:10]
    offset = request.args.get("offset", 0, type=int)
    args = []
    sql = "SELECT r.key,r.title,r.status,r.domain FROM records r "
    if terms:
        sql += "JOIN search ON search.rowid=r.rowid WHERE search MATCH ? "
        args.append(" AND ".join('"' + t + '"*' for t in terms))
    else:
        sql += "WHERE 1 "
    if domain:
        sql += "AND r.domain=? "
        args.append(domain)
    if request.args.get("queue") == "1":
        g.db.create_function(
            "digest", 1, lambda value: hashlib.sha256(value.encode()).hexdigest()
        )
        sql += """AND r.key IN (SELECT record FROM audit)
                AND ((SELECT source_hash FROM audit WHERE record=r.key ORDER BY id DESC LIMIT 1)
                    IS NOT digest(r.body) OR """

        sql += "(SELECT decision FROM audit WHERE record=r.key ORDER BY id DESC LIMIT 1) IN (\x27pending\x27,\x27disputed\x27)) "
    sql += (
        "ORDER BY rank,r.key" if terms else "ORDER BY r.title,r.key"
    ) + " LIMIT 31 OFFSET ?"
    result = rows(sql, args + [max(offset, 0)])
    return {"items": result[:30], "more": len(result) > 30}


@app.get("/api/record")
def record():
    key = request.args.get("key", "")
    result = rows("SELECT * FROM records WHERE key=?", [key])
    if not result:
        abort(404)
    item = result[0]
    item["revision"] = hashlib.sha256(item["body"].encode()).hexdigest()
    item["body"] = json.loads(item["body"])
    item["history"] = rows("SELECT * FROM audit WHERE record=? ORDER BY id DESC", [key])
    item["edges"] = rows(
        """SELECT e.*,a.title AS fromTitle,b.title AS toTitle,o.status
        FROM edges e LEFT JOIN records a ON a.key=e.src LEFT JOIN records b ON b.key=e.dst
        LEFT JOIN records o ON e.origin=o.key WHERE e.src=? OR e.dst=? OR e.origin=? ORDER BY e.label,e.dst""",
        [key] * 3,
    )
    item["analysis"] = analysis.get(key)
    return item


@app.post("/api/review")
def review():
    if g.role != "reviewer" or request.headers.get("X-Labs") != "review":
        abort(403)
    data = request.get_json()
    if not isinstance(data, dict) or not all(
        isinstance(data.get(k), str) for k in ("key", "decision", "note")
    ):
        abort(400)
    key, decision, note = data["key"], data["decision"], data["note"].strip()
    if (
        decision not in ("pending", "reviewed", "disputed")
        or not 1 <= len(note) <= 2000
    ):
        abort(400)
    source = rows("SELECT body FROM records WHERE key=?", [key])
    if not source:
        abort(404)
    revision = hashlib.sha256(source[0]["body"].encode()).hexdigest()
    if data.get("revision", revision) != revision:
        abort(409)
    with g.db:
        g.db.execute(
            "INSERT INTO audit(record,actor,decision,note,source_hash) VALUES(?,?,?,?,?)",
            (key, g.actor, decision, note, revision),
        )
    return {"saved": True}, 201


@app.get("/api/engine/<name>")
def engine(name):
    from http.client import HTTPConnection, HTTPException
    from urllib.parse import urlencode

    headers = {}
    if name == "text":
        query = request.args.get("q", "").strip()
        if not 1 <= len(query) <= 150:
            abort(400)
        host, port, path = (
            "corpus",
            4310,
            "/v1/search?" + urlencode({"q": query, "limit": 10}),
        )
    elif name == "law":
        case = request.args.get("id", "")
        if not re.fullmatch("[A-Za-z0-9_-]{1,150}", case):
            abort(400)
        if g.role != "reviewer":
            abort(403)
        token = os.environ.get("LABS_AWS_TOKEN")
        if not token:
            return {"error": "Token layanan LAW belum dikonfigurasi"}, 503
        headers["Authorization"] = "Bearer " + token
        host, port, path = "law", 3000, "/api/v1/aws/cases/" + case + "/graph"
    else:
        abort(404)
    conn = HTTPConnection(host, port, timeout=6)
    try:
        conn.request("GET", path, headers=headers)
        res = conn.getresponse()
        if res.status != 200:
            return {"error": "Engine HTTP " + str(res.status)}, 502
        return {"result": json.loads(res.read(2000000))}
    except (HTTPException, OSError, ValueError):
        return {"error": "Engine tidak tersedia. Periksa profil engines."}, 503
    finally:
        conn.close()

from services import api as services_api
app.register_blueprint(services_api)
