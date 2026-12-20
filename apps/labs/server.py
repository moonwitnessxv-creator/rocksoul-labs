import os, sqlite3, re, json, secrets
from flask import Flask, request, g, abort, send_from_directory
from indexer import STATE,CAT,build

app=Flask(__name__,static_folder=None)
app.config["MAX_CONTENT_LENGTH"]=16384
users={role:os.getenv("LABS_"+role.upper(),"") for role in ("reader","reviewer")}
if len(users["reviewer"])<16 or users["reader"] and (len(users["reader"])<16 or users["reader"]==users["reviewer"]):
    raise RuntimeError("Use distinct passwords of at least 16 characters")
if not CAT.exists():
    build()
with sqlite3.connect(STATE/"reviews.db") as conn:
    conn.execute("""CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, record TEXT,actor TEXT, decision TEXT,note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    conn.execute("CREATE INDEX IF NOT EXISTS history ON audit(record,id)")
conn.close()

@app.before_request
def auth():
    if request.path=="/health":
        return
    a=request.authorization
    if not a or a.type!="basic" or not users.get(a.username) or not secrets.compare_digest(users[a.username].encode(),(a.password or "").encode()):
        return "Login required",401,{"WWW-Authenticate":'Basic realm="Rocksoul", charset="UTF-8"'}
    g.role=a.username
    g.db=sqlite3.connect(STATE/"reviews.db",timeout=10)
    g.db.row_factory=sqlite3.Row
    g.db.execute("ATTACH DATABASE ? AS catalog",(str(CAT),))

@app.teardown_request
def close(error):
    if "db" in g:
        g.db.close()

@app.after_request
def headers(response):
    response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
    return response

@app.get("/health")
def health():
    return {"ready":CAT.exists()},200 if CAT.exists() else 503

@app.get("/")
@app.get("/<asset>")
def ui(asset="index.html"):
    if asset not in ("index.html","labs.css","labs.js"):
        abort(404)
    return send_from_directory(app.root_path,asset)

def rows(sql,args=()):
    return [dict(x) for x in g.db.execute(sql,args)]

@app.get("/api/domains")
def domains():
    return {"role":g.role,"counts":rows("SELECT domain,count(*) total FROM records GROUP BY domain")}

@app.get("/api/search")
def search():
    domain=request.args.get("domain","")
    terms=re.findall(r"\w+",request.args.get("q","")[:150])[:10]
    offset=request.args.get("offset",0,type=int)
    args=[]
    sql="SELECT r.key,r.title,r.status,r.domain FROM records r "
    if terms:
        sql+="JOIN search ON search.rowid=r.rowid WHERE search MATCH ? "
        args.append(" AND ".join('"'+t+'"*' for t in terms))
    else:
        sql+="WHERE 1 "
    if domain:
        sql+="AND r.domain=? "
        args.append(domain)
    if request.args.get("queue")=="1":
        sql+="AND (SELECT decision FROM audit WHERE record=r.key ORDER BY id DESC LIMIT 1) IN (\x27pending\x27,\x27disputed\x27) "
    sql+=("ORDER BY rank,r.key" if terms else "ORDER BY r.title,r.key")+" LIMIT 31 OFFSET ?"
    result=rows(sql,args+[max(offset,0)])
    return {"items":result[:30],"more":len(result)>30}

@app.get("/api/record")
def record():
    key=request.args.get("key","")
    result=rows("SELECT * FROM records WHERE key=?",[key])
    if not result:
        abort(404)
    item=result[0]
    item["body"]=json.loads(item["body"])
    item["history"]=rows("SELECT * FROM audit WHERE record=? ORDER BY id DESC",[key])
    item["edges"]=rows("""SELECT e.*,a.title AS fromTitle,b.title AS toTitle,o.status
        FROM edges e LEFT JOIN records a ON a.key=e.src LEFT JOIN records b ON b.key=e.dst
        LEFT JOIN records o ON e.origin=o.key WHERE e.src=? OR e.dst=? OR e.origin=? ORDER BY e.label,e.dst""",[key]*3)
    return item

@app.post("/api/review")
def review():
    if g.role!="reviewer" or request.headers.get("X-Labs")!="review":
        abort(403)
    data=request.get_json()
    if not isinstance(data,dict) or not all(isinstance(data.get(k),str) for k in ("key","decision","note")):
        abort(400)
    key,decision,note=data["key"],data["decision"],data["note"].strip()
    if decision not in ("pending","reviewed","disputed") or not 1<=len(note)<=2000:
        abort(400)
    if not rows("SELECT key FROM records WHERE key=?",[key]):
        abort(404)
    with g.db:
        g.db.execute("INSERT INTO audit(record,actor,decision,note) VALUES(?,?,?,?)",(key,g.role,decision,note))
    return {"saved":True},201
