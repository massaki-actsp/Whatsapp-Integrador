import consultas
import os, re, time, json, secrets, threading, unicodedata, io
from collections import deque
from urllib.parse import urlsplit
import requests, qrcode
from flask import Flask, request, abort, render_template, redirect, g, Response
from werkzeug.security import check_password_hash
from waitress import serve
from armazenamento import ROOT, CLOUD, DAYS, db, now, ident, seal, read, init, purge

os.umask(0o077)
app = Flask(__name__, static_folder=None)
HOST = os.getenv("HOST_PUBLICO", "")
if CLOUD and not re.fullmatch(r"[a-z0-9.-]+", HOST):
    raise SystemExit("Defina HOST_PUBLICO sem https ou caminho.")
app.config.update(
    TRUSTED_HOSTS=[HOST] if CLOUD else ["localhost", "127.0.0.1"],
    MAX_CONTENT_LENGTH=131072,
)
ADMIN = os.environ["ADMIN_HASH"]
READER = os.getenv("LEITOR_HASH")
KEY = os.environ["PONTE_TOKEN"]
URL = os.getenv("URL_GESTAO", "")
if len(KEY) < 48 or not ADMIN.startswith("scrypt:") or KEY == os.environ["CHAVE_DADOS"]:
    raise SystemExit("Confira os segredos.")
if URL and not (
    urlsplit(URL).scheme == "https"
    or (not CLOUD and URL == "http://127.0.0.1:5051/api")
):
    raise SystemExit("URL de gestão inválida.")
sessions = {}
attempts = deque()
lock = threading.RLock()
qr = ("", 0)
last_poll = 0
cookie = "__Host-painel" if CLOUD else "painel_local"
RULES = json.loads(
    (
        ROOT
        / (
            "regras.local.json"
            if (ROOT / "regras.local.json").exists()
            else "regras.json"
        )
    ).read_text("utf8")
)
FIELDS = {"titulo", "remetente", "conteudo"}
for rule in RULES:
    conditions = rule["se"]
    if (
        not conditions
        or not set(conditions) <= FIELDS
        or not rule["destino"]
        or any(
            not isinstance(v, list)
            or not v
            or any(not isinstance(s, str) or not s.strip() for s in v)
            for v in conditions.values()
        )
    ):
        raise ValueError("Regra inválida em regras.json")


def normalize(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.casefold())
        if not unicodedata.combining(c)
    )


def route(msg):
    for rule in RULES:
        for field, options in rule["se"].items():
            if field == "remetente":
                match = msg[field] in options
            else:
                match = any(normalize(s) in normalize(msg[field]) for s in options)
            if not match:
                break
        else:
            return rule["destino"]


def audit(event):
    with db() as q:
        q(
            "INSERT INTO auditoria VALUES(?,?,?)",
            (now(), getattr(g, "role", "anonimo"), event),
        )


def password(role, pw):
    with lock:
        while attempts and attempts[0] < now() - 60:
            attempts.popleft()
        if len(attempts) >= 10:
            abort(429)
        attempts.append(now())
    target = {"admin": ADMIN, "leitor": READER}.get(role)
    valid = check_password_hash(target or ADMIN, pw[:129])
    return bool(valid and target and len(pw) <= 128)


@app.before_request
def access():
    g.nonce = secrets.token_urlsafe(24)
    if request.endpoint is None:
        abort(404)
    if request.method == "OPTIONS":
        return
    if request.endpoint == "login":
        if request.method == "POST" and request.headers.get("X-Login") != "1":
            abort(403)
        return
    if request.endpoint in (
        "receber",
        "proxima",
        "resultado",
        "codigo",
        "saudar",
        "retorno",
        "status_ponte",
        "diagnostico_descarte",
    ):
        if not secrets.compare_digest(
            request.headers.get("Authorization", "").encode(),
            ("Bearer " + KEY).encode(),
        ):
            abort(401)
        return
    sid = request.cookies.get(cookie, "")
    with lock:
        s = sessions.get(sid)
        if not s or s["exp"] <= now():
            sessions.pop(sid, None)
            if request.path == "/":
                return redirect("/login")
            abort(401)
    g.role = s["role"]
    g.csrf = s["csrf"]
    if request.endpoint not in ("home", "dados", "sair") and g.role != "admin":
        abort(403)
    if request.endpoint != "home" and request.headers.get("X-Painel") != g.csrf:
        abort(403)


@app.after_request
def headers(r):
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; script-src 'nonce-"
            + getattr(g, "nonce", "")
            + "'; style-src 'unsafe-inline'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )
    if CLOUD:
        r.headers["Strict-Transport-Security"] = "max-age=31536000"
    return r


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    role = request.form.get("usuario", "")
    if not password(role, request.form.get("senha", "")):
        audit("login_negado")
        abort(401)
    g.role = role
    audit("login")
    sid = secrets.token_urlsafe(40)
    with lock:
        for k in list(sessions):
            if sessions[k]["exp"] <= now():
                del sessions[k]
        sessions.pop(request.cookies.get(cookie, ""), None)
        sessions[sid] = dict(role=role, csrf=secrets.token_urlsafe(), exp=now() + 1800)
    r = Response(status=204)
    r.set_cookie(
        cookie,
        sid,
        secure=CLOUD,
        httponly=True,
        samesite="Strict",
        max_age=1800,
        path="/",
    )
    return r


@app.post("/ui/sair")
def sair():
    with lock:
        sessions.pop(request.cookies.get(cookie, ""), None)
    r = Response(status=204)
    r.delete_cookie(cookie, secure=CLOUD, path="/")
    return r


@app.get("/")
def home():
    audit("abriu_painel")
    return render_template(
        "painel.html", token=g.csrf, admin=g.role == "admin", dias=DAYS
    )


@app.post("/ponte/qr")
def codigo():
    global qr, last_poll
    code = request.get_json().get("codigo", "")
    if not isinstance(code, str) or len(code) > 1500:
        abort(400)
    qr = (code, now() + 25)
    if code:
        last_poll = 0
    return "", 204


@app.post("/ui/qr")
def mostrar():
    if not password("admin", request.get_json().get("senha", "")):
        audit("qr_negado")
        abort(403)
    code, exp = qr
    if not code or exp <= now():
        return "", 204
    audit("qr_exibido")
    img = io.BytesIO()
    qrcode.make(code).save(img, format="PNG")
    return Response(img.getvalue(), mimetype="image/png")


def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def rules(q):
    return [read(row) for row in q("SELECT corpo FROM regras ORDER BY id")]


@app.get("/ui/dados")
def dados():
    with db() as q:
        rows = q(
            "SELECT * FROM mensagens WHERE criado>=? ORDER BY criado DESC,id LIMIT 300",
            (now() - DAYS * 86400,),
        )
        msgs = []
        for r in rows:
            d = read(r)
            msgs.append(
                dict(
                    d["m"],
                    estado=r["estado"],
                    grupo=d["grupo"],
                    telefone=d["telefone"] if g.role == "admin" else None,
                )
            )
        return dict(
            mensagens=msgs,
            regras=rules(q) if g.role == "admin" else [],
            online=now() - last_poll < 12,
        )


@app.post("/ui/regra")
def regra():
    d = request.get_json()
    rid = d.get("id") or secrets.token_hex(16)
    if not isinstance(rid, str) or not re.fullmatch("[0-9a-f]{32}", rid):
        abort(400)
    audit("alteracao_regra")
    with db() as q:
        if d.get("excluir"):
            q("DELETE FROM regras WHERE id=?", (rid,))
            return "", 204
        frase, texto = d["frase"].strip(), d["texto"].strip()
        tel = re.sub("[ ()+-]", "", d["telefone"])
        if not (
            0 < len(frase) <= 500
            and 0 < len(texto) <= 3000
            and (tel == "remetente" or re.fullmatch("[1-9][0-9]{7,14}", tel))
        ):
            return "Confira a frase, resposta e número.", 400
        obj = dict(
            frase=frase,
            texto=texto,
            telefone=tel,
            id=rid,
            ativa=bool(d["ativa"]),
            contem=bool(d.get("contem")),
        )
        key = ident("regra:" + norm(frase))
        if q("SELECT 1 FROM regras WHERE chave=? AND id<>?", (key, rid)).fetchone():
            return "Esta frase já está cadastrada.", 409
        if d.get("id"):
            if not q(
                "UPDATE regras SET corpo=?,chave=? WHERE id=?", (seal(obj), key, rid)
            ).rowcount:
                return "Regra removida.", 409
        else:
            q("INSERT INTO regras VALUES(?,?,?)", (rid, seal(obj), key))
    return "", 204


@app.post("/mensagens")
def receber():
    d = request.get_json()
    fields = FIELDS | {"id", "data", "conversa"}
    if not isinstance(d, dict) or any(
        not isinstance(d.get(k), str) or not d[k].strip() for k in fields
    ):
        abort(400)
    m = {k: d[k] for k in fields}
    group = m["conversa"].endswith("@g.us")
    if group and os.getenv("GRUPOS") != "1":
        return "", 204
    if not group and not re.fullmatch(r"[0-9]+@(lid|c\.us)", m["conversa"]):
        abort(400)
    dest = route(m) if URL else None
    body = norm(m["conteudo"])
    with db() as q:
        tel = txt = None
        state = "Grupo ignorado" if group else "Sem regra"
        if not group:
            for r in sorted(rules(q), key=lambda x: -len(norm(x["frase"]))):
                k = norm(r["frase"])
                if r["ativa"] and (
                    body == k
                    or (
                        r["contem"]
                        and re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", body)
                    )
                ):
                    tel = (
                        m["conversa"] if r["telefone"] == "remetente" else r["telefone"]
                    )
                    txt = r["texto"]
                    state = "Pendente"
                    break
        data = seal(dict(m=m, grupo=group, telefone=tel, texto=txt, destino=dest))
        q(
            "INSERT INTO mensagens(id,corpo,criado,estado,gestao) VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING",
            (ident("msg:" + m["id"]), data, now(), state, int(bool(dest))),
        )
    return "", 202


@app.post("/ponte/saudacao")
def saudar():
    d = request.get_json()
    contato = d["contato"]
    if not re.fullmatch(r"[0-9]+@(lid|c\.us)", contato):
        abort(400)
    with db() as q:
        ok = q(
            """INSERT INTO saudacoes VALUES(?,?) ON CONFLICT(id) DO UPDATE SET expira=excluded.expira
                WHERE saudacoes.expira<=?""",
            (ident("oi:" + contato), now() + 86400, now()),
        ).rowcount
        return {"permitido": bool(ok)}


@app.post("/ponte/status")
def status_ponte():
    # Diagnóstico somente leitura, sem retirar tarefas nem informar dados cadastrais.
    with db() as q:
        rows = q("SELECT envio,COUNT(*) AS total FROM consultas GROUP BY envio").fetchall()
        return dict(agenda={r["envio"]: r["total"] for r in rows}, versao="3.2.8")


@app.post("/ponte/diagnostico-descarte")
def diagnostico_descarte():
    # Somente em instalação local, autenticada com o token da ponte.
    if CLOUD:
        abort(404)
    with db() as q:
        return consultas.alvo_diagnostico_descarte(q)


@app.post("/ponte/proxima")
def proxima():
    global last_poll, qr
    last_poll = now()
    qr = ("", 0)
    opts = request.get_json(silent=True) or {}
    if not isinstance(opts, dict):
        abort(400)
    with db() as q:
        if opts.get("agenda") is True and opts.get("preferir_agenda") is True:
            agenda = consultas.proxima(q)
            if isinstance(agenda, dict):
                return agenda
        row = q(
            """UPDATE mensagens SET estado='Em envio' WHERE id=(
                SELECT id FROM mensagens WHERE estado='Pendente' AND criado>=? ORDER BY criado LIMIT 1)
                AND estado='Pendente' RETURNING id,corpo""",
            (now() - 600,),
        ).fetchone()
        if not row:
            if opts.get("agenda") is True:
                return consultas.proxima(q)
            return "", 204
        d = read(row)
        return dict(id=row["id"], telefone=d["telefone"], texto=d["texto"])


@app.post("/ponte/resultado")
def resultado():
    d = request.get_json()
    if not isinstance(d,dict) or not isinstance(d.get("id"),str):
        abort(400)
    if d["id"].startswith("descarte:"):
        with db() as q:
            consultas.resultado_descarte(q,d)
        return "",204
    if d.get("estado") not in ("Enviada", "Falhou", "Número inválido", "Sem confirmação"):
        abort(400)
    with db() as q:
        if d["id"].startswith("recibo:"):
            consultas.resultado_recibo(q,d)
            return "",204
        if d["id"].startswith("agenda:"):
            consultas.resultado(q, d)
            return "", 204
        q(
            "UPDATE mensagens SET estado=? WHERE id=? AND estado='Em envio'",
            (d["estado"], d["id"]),
        )
    return "", 204


@app.post("/ui/titular")
def titular():
    d = request.get_json()
    pessoa = d["remetente"].strip()
    if not pessoa or d["acao"] not in ("exportar", "apagar"):
        abort(400)
    if not password("admin", d["senha"]):
        abort(403)
    apagar = d["acao"] == "apagar"
    audit("apagamento" if apagar else "exportacao")
    registros = []
    with db() as q:
        for row in q("SELECT id,corpo FROM mensagens").fetchall():
            obj = read(row)
            if pessoa in (obj["m"]["remetente"], obj["m"]["conversa"]):
                registros.append(obj["m"])
                if apagar:
                    q("DELETE FROM mensagens WHERE id=?", (row["id"],))
        for row in q("SELECT * FROM consultas").fetchall():
            item = read(row)
            if pessoa in [
                item["telefone"],
                item["telefone"] + "@c.us",
                *item.get("ids", []),
            ]:
                registros.append(dict(consultas.exibir(row), historico=consultas.historico(q,row["id"])))
                if apagar:
                    q("DELETE FROM consultas WHERE id=?", (row["id"],))
        if apagar:
            q("DELETE FROM saudacoes WHERE id=?", (ident("oi:" + pessoa),))
    return dict(total=len(registros), mensagens=[] if apagar else registros)


def deliver():
    with db() as q:
        row = q(
            "SELECT * FROM mensagens WHERE gestao=1 AND proxima<=? AND criado>=? ORDER BY criado LIMIT 1",
            (now(), now() - 86400 * DAYS),
        ).fetchone()
    if not row:
        return
    d = read(row)
    headers = {"Idempotency-Key": row["id"]}
    if os.getenv("TOKEN_GESTAO"):
        headers["Authorization"] = "Bearer " + os.environ["TOKEN_GESTAO"]
    try:
        with requests.post(
            URL,
            json=dict(d["m"], destino=d["destino"]),
            headers=headers,
            timeout=(4, 12),
            allow_redirects=False,
            stream=True,
        ) as r:
            ok = 200 <= r.status_code < 300
    except requests.RequestException:
        ok = False
    with db() as q:
        q(
            "UPDATE mensagens SET gestao=?,tentativas=tentativas+1,proxima=? WHERE id=?",
            (
                int(not ok),
                now() + min(900, 5 * 2 ** min(8, row["tentativas"])),
                row["id"],
            ),
        )


def worker():
    seguinte = 0
    while True:
        try:
            if now() >= seguinte:
                purge()
                seguinte = now() + 60
            if URL:
                deliver()
        except Exception:
            app.logger.warning(
                "Falha na manutenção ou entrega. Verifique banco e destino."
            )
        time.sleep(2)


consultas.registrar(app, audit)

if __name__ == "__main__":
    init()
    purge()
    threading.Thread(target=worker, daemon=True).start()
    print("Painel iniciado", flush=True)
    serve(
        app,
        host="0.0.0.0" if CLOUD else "127.0.0.1",
        port=int(os.getenv("PORT", "5050")),
    )
