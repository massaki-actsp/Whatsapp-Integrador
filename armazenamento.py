import os, sqlite3, time, json, hmac
from contextlib import contextmanager, closing
from pathlib import Path
from cryptography.fernet import Fernet
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
PG = os.getenv("PGHOST")
CLOUD = bool(os.getenv("RENDER") or os.getenv("NUVEM") == "1")
if CLOUD and not PG:
    raise SystemExit("Configure PostgreSQL antes de publicar.")
CIPHER = Fernet(os.environ["CHAVE_DADOS"].encode())
DAYS = int(os.getenv("RETENCAO_DIAS", "7"))
if not 1 <= DAYS <= 90:
    raise SystemExit("Retenção deve ser de 1 a 90 dias.")
LOCAL = ROOT / "privado.db"


def ident(s):
    return hmac.digest(os.environ["CHAVE_DADOS"].encode(), s.encode(), "sha256").hex()


def seal(d):
    return CIPHER.encrypt(json.dumps(d, ensure_ascii=False).encode()).decode()


def read(r):
    return json.loads(CIPHER.decrypt(r["corpo"].encode()))


def now():
    return int(time.time())


def postgres():
    if os.environ["PGUSER"].split(".")[0] != "zap_app":
        raise RuntimeError("Use somente a conta restrita zap_app.")
    return psycopg.connect(
        host=PG,
        port=int(os.getenv("PGPORT", "5432")),
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
        dbname=os.getenv("PGDATABASE", "postgres"),
        sslmode="verify-full",
        sslrootcert=os.environ["PGSSLROOTCERT"],
        connect_timeout=6,
        prepare_threshold=None,
        row_factory=dict_row,
    )


@contextmanager
def db():
    c = postgres() if PG else sqlite3.connect(LOCAL, timeout=8)
    try:
        if PG:
            c.execute("SET LOCAL search_path TO zap_privado")
        else:
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA secure_delete=ON")
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("BEGIN IMMEDIATE")

        def run(sql, args=()):
            return c.execute(sql.replace("?", "%s") if PG else sql, args)

        yield run
        c.commit()
    finally:
        c.close()


def init():
    if not PG:
        with closing(sqlite3.connect(LOCAL)) as c, c:
            c.executescript((ROOT / "esquema.sql").read_text(encoding="utf8"))
            c.execute("BEGIN IMMEDIATE")
            if "reclamado" not in {r[1] for r in c.execute("PRAGMA table_info(consultas)")}:
                c.execute("ALTER TABLE consultas ADD COLUMN reclamado BIGINT")
        LOCAL.chmod(0o600)
    with db() as q:
        q("SELECT reclamado FROM consultas LIMIT 1")
        q("SELECT id FROM agenda_eventos LIMIT 1")
        for table in ["regras", "mensagens", "consultas"]:
            row = q("SELECT corpo FROM " + table + " LIMIT 1").fetchone()
            if row:
                read(row)


def purge():
    with db() as q:
        q("DELETE FROM consultas WHERE horario<?", (now() - 86400 * DAYS,))
        q("""UPDATE agenda_eventos SET recibo='Expirado' WHERE recibo='Pendente'
             AND (momento<? OR consulta IN (SELECT id FROM consultas WHERE horario<=?))""",
          ((now()-3600)*1000, now()))
        q("UPDATE agenda_eventos SET recibo=CASE WHEN evento='Descarte de enquete' THEN 'Verificar exclusão' ELSE 'Verificar envio' END WHERE recibo='Enviando' AND reclamado<?",
          (now()-900,))
        q(
            "UPDATE consultas SET envio='Expirado' WHERE envio='Na fila' AND (horario<=? OR criado<?)",
            (now(), now() - 3600),
        )
        q(
            "UPDATE consultas SET envio='Verificar envio' WHERE envio='Enviando' AND COALESCE(reclamado,criado)<?",
            (now() - 900,),
        )
        q("DELETE FROM mensagens WHERE criado<?", (now() - 86400 * DAYS,))
        q("DELETE FROM saudacoes WHERE expira<=?", (now(),))
        q("DELETE FROM auditoria WHERE momento<?", (now() - 86400 * 30,))
        q(
            "UPDATE mensagens SET estado='Expirada' WHERE estado='Pendente' AND criado<?",
            (now() - 600,),
        )
        q(
            "UPDATE mensagens SET estado='Sem confirmação' WHERE estado='Em envio' AND criado<?",
            (now() - 720,),
        )
