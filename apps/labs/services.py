"""Same-origin adapters. Only fixed service names and explicit operations are exposed."""
import json
from html import escape
import os
import re
import sqlite3
from http.client import HTTPConnection, HTTPException
from urllib.parse import urlencode

from flask import Blueprint, Response, abort, g, request, send_from_directory

from indexer import STATE

api = Blueprint("services", __name__)
with sqlite3.connect(STATE / "reviews.db") as db:
    db.execute("""CREATE TABLE IF NOT EXISTS submissions(
        id INTEGER PRIMARY KEY, actor TEXT NOT NULL, case_id TEXT NOT NULL,
        body TEXT NOT NULL, source TEXT NOT NULL, state TEXT DEFAULT 'pending',
        created TEXT DEFAULT CURRENT_TIMESTAMP, reviewer TEXT, note TEXT, decided TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS author_items ON submissions(actor,id)")
db.close()


def upstream(host, port, path, headers=None, binary=False):
    connection = HTTPConnection(host, port, timeout=10)
    try:
        connection.request("GET", path, headers=headers or {})
        response = connection.getresponse()
        if response.status != 200:
            return {"error": host, "status": response.status}, 404 if response.status == 404 else 502
        body = response.read(16_777_217)
        if len(body) > 16_777_216:
            abort(502)
        if binary:
            return Response(body, content_type=response.getheader("Content-Type"))
        return json.loads(body)
    except (OSError, HTTPException, ValueError):
        return {"error": "Layanan tidak tersedia", "service": host}, 503
    finally:
        connection.close()


@api.get("/public/correlation/<path:operation>")
@api.get("/api/v1/correlation/<path:operation>")
def correlation(operation):
    if not re.fullmatch(r"cases|graph|freshness|edges/[A-Za-z0-9_-]+/provenance", operation):
        abort(404)
    query = urlencode({k: request.args[k][:200] for k in ("q","case_id") if k in request.args})
    return upstream("correlation", 8787, "/api/v1/correlation/"+operation+"?"+query)


@api.get("/api/v1/aws/<path:operation>")
def law(operation):
    if g.role != "reviewer":
        abort(403)
    if not re.fullmatch(r"cases/[A-Za-z0-9_-]+(?:/graph|/history)?|sources(?:/[A-Za-z0-9_-]+/revisions)?|observability|research/reviews", operation):
        abort(404)
    token = os.getenv("LABS_AWS_TOKEN")
    if not token:
        # Without a service credential, expose only already-indexed research.
        if operation == "sources":
            rows = g.db.execute("SELECT body FROM records WHERE domain='LAW' AND path LIKE '%/aws/sources/%'")
            return {"mode": "snapshot", "data": [json.loads(r[0]) for r in rows]}
        match = re.fullmatch(r"cases/([A-Za-z0-9_-]+)(/graph)?",operation)
        if not match:
            return {"error":"Operasi ini memerlukan token LAW"},503
        if match[2]:
            row = g.db.execute("SELECT body FROM records WHERE domain='LAW' AND path LIKE '%/case_graphs/%' AND json_extract(body,'$.case_ref')=?", (match[1],)).fetchone()
        else:
            row = g.db.execute("SELECT body FROM records WHERE key=? AND path LIKE '%/cases/%'",("LAW:"+match[1],)).fetchone()
        if not row:
            return {"error":"Kasus tidak tersedia di snapshot LAW"},404
        return {"mode":"snapshot","data":json.loads(row[0])}
    return upstream("law",3000,"/api/v1/aws/"+operation,{"Authorization":"Bearer "+token})


@api.get("/api/session")
def session():
    from socket import gethostbyname
    try:
        gethostbyname("web")
        surfaces=True
    except OSError:
        surfaces=False
    return {"actor":g.actor,"role":g.role,"surfaces":surfaces}


@api.route("/api/submissions",methods=["GET","POST"])
def submissions():
    if request.method == "GET":
        sql = "SELECT * FROM submissions"
        args = []
        if g.role != "reviewer":
            sql += " WHERE actor=?"
            args.append(g.actor)
        if request.args.get("case_id"):
            sql += (" AND " if args else " WHERE ")+"case_id=?"
            args.append(request.args["case_id"])
        page=max(0,request.args.get("page",0,type=int))
        items=g.db.execute(sql+" ORDER BY id DESC LIMIT 51 OFFSET ?",args+[page*50]).fetchall()
        return {"items":[dict(row) for row in items[:50]],"more":len(items)>50}
    data = payload()
    fields = [field(data,"case_id",150),field(data,"body",6000),field(data,"source",1500,False)]
    with g.db:
        item=g.db.execute("INSERT INTO submissions(actor,case_id,body,source) VALUES(?,?,?,?)",[g.actor,*fields])
    return {"id":item.lastrowid,"state":"pending"},201


def payload():
    if request.headers.get("X-Labs")!="community":
        abort(403)
    data=request.get_json()
    if not isinstance(data,dict):
        abort(400)
    return data


def field(data,key,limit,required=True):
    value=data.get(key,"")
    if not isinstance(value,str) or len(value)>limit or (required and not value.strip()):
        abort(400)
    return value.strip()


@api.post("/api/submissions/<int:item>/decision")
def decide(item):
    if g.role!="reviewer":
        abort(403)
    data=payload()
    state=field(data,"state",20)
    if state not in ("accepted","rejected"):
        abort(400)
    note=field(data,"note",2000)
    with g.db:
        result=g.db.execute("""UPDATE submissions SET reviewer=?,note=?,state=?,decided=CURRENT_TIMESTAMP
            WHERE id=? AND state='pending'""",(g.actor,note,state,item))
        if result.rowcount!=1:
            abort(409)
    return {"id":item,"state":state}


@api.get("/suite/navigation.js")
def navigation():
    return send_from_directory(api.root_path,"navigation.js")


def allowed(service):
    if service not in ("community","platform","web"):
        abort(404)
    if service=="platform" and g.role!="reviewer":
        abort(403)


@api.get("/_ui/<service>/<path:asset>")
def assets(service,asset):
    allowed(service)
    if not re.fullmatch(r"[a-zA-Z0-9_./@-]+",asset) or ".." in asset:
        abort(404)
    return upstream(service,80,"/"+asset,binary=True)


@api.get("/<path:route>")
def surface(route):
    name=route.split("/")[0]
    if name in ("web","aws"):
        service="web"
    elif name in ("community","threads","saved","proposals","notifications","login","auth"):
        service="community"
    elif name in ("dashboard","users","authorization","moderation","cases","service-status","audit","settings","profile","system-states"):
        service="platform"
    else:
        abort(404)
    allowed(service)
    response=upstream(service,80,"/index.html",binary=True)
    if isinstance(response,Response):
        html=response.get_data(as_text=True).replace("<html", '<html data-actor="'+escape(g.actor,quote=True)+'"',1)
        html=re.sub(r'((?:src|href)=["\x27])/assets/',r'\1/_ui/'+service+'/assets/',html)
        html=html.replace("</body>",'<script src="/suite/navigation.js" defer></script></body>')
        response.set_data(html)
    return response
